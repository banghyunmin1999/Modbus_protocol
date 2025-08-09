#!/usr/bin/env python3
"""
Modbus TCP 서버 시뮬레이터
실제 열화상 카메라나 SITCMS 같은 장비처럼 동작하는 가상의 온도 센서 데이터를 제공하는 서버
"""

# Modbus 서버 관련 라이브러리 (최신 버전)
from pymodbus.server import StartTcpServer  # TCP 서버 시작 함수
from pymodbus.device import ModbusDeviceIdentification  # 장비 정보 설정
from pymodbus.datastore import ModbusSequentialDataBlock, ModbusSlaveContext, ModbusServerContext  # 데이터 저장소

# 시스템 라이브러리
import threading  # 멀티스레딩 (온도 시뮬레이션을 별도 스레드에서 실행)
import time      # 시간 관련 함수
import random    # 랜덤 노이즈 생성
import math      # 수학 함수 (사인파 생성용)

class TemperatureSimulator:
    """
    온도 데이터를 실시간으로 시뮬레이션하는 클래스
    실제 열화상 카메라의 ROI 온도 변화를 모방
    """
    def __init__(self, datastore):
        """
        초기화 함수
        Args:
            datastore: Modbus 데이터를 저장할 저장소 객체
        """
        self.datastore = datastore  # Modbus 레지스터 데이터 저장소
        self.running = True         # 시뮬레이션 실행 상태 플래그
        
    def simulate_temperature_data(self):
        """
        실시간으로 온도 데이터를 시뮬레이션하는 메인 함수
        별도 스레드에서 계속 실행되면서 온도 데이터를 업데이트
        """
        base_temp = 250  # 기준 온도 25.0도 (Modbus에서는 0.1도 단위로 저장: 250 = 25.0도)
        
        while self.running:  # 시뮬레이션이 중지될 때까지 계속 실행
            
            # ROI(관심영역) 1번부터 5번까지의 온도 데이터 생성
            for i in range(5):
                # 실제같은 온도 변화 생성:
                # 1. 사인파로 주기적인 변화 (시간에 따라 천천히 변함)
                # 2. 각 ROI마다 다른 위상(+i)으로 서로 다른 패턴
                # 3. 랜덤 노이즈로 실제 센서의 불규칙성 모방
                sine_wave = int(50 * math.sin(time.time() * 0.1 + i))  # ±5도 범위의 사인파
                noise = random.randint(-20, 20)  # ±2도 범위의 랜덤 노이즈
                temp = base_temp + sine_wave + noise
                
                # Modbus Holding Register에 온도 데이터 저장
                # - 데이터 타입 3 = Holding Registers (읽기/쓰기 가능)
                # - 주소 1000+i = ROI 1~5의 온도 (1000, 1001, 1002, 1003, 1004)
                # - [temp] = 저장할 값 (리스트 형태로 전달)
                self.datastore[1].setValues(3, 1000 + i, [temp])
            
            # 시스템 상태 정보 업데이트
            timestamp = int(time.time()) % 65536  # 현재 시간을 16bit 정수로 변환 (0~65535)
            self.datastore[1].setValues(3, 2000, [timestamp])  # 주소 2000: 타임스탬프
            self.datastore[1].setValues(3, 2001, [1])          # 주소 2001: 시스템 상태 (1=정상, 0=오류)
            
            time.sleep(0.5)  # 0.5초 대기 후 다음 업데이트 (실시간성 구현)
    
    def stop(self):
        """시뮬레이션 중지"""
        self.running = False

def run_server():
    """
    Modbus TCP 서버를 실행하는 메인 함수
    실제 SITCMS나 열화상 카메라 장비 역할을 수행
    """
    
    # Modbus 데이터 저장소 초기화
    # Modbus는 4가지 데이터 타입을 가짐:
    store = ModbusSlaveContext(
        di=ModbusSequentialDataBlock(0, [0]*100),      # Discrete Inputs (1x): 디지털 입력 (읽기전용)
        co=ModbusSequentialDataBlock(0, [0]*100),      # Coils (0x): 디지털 출력 (읽기/쓰기)
        hr=ModbusSequentialDataBlock(0, [0]*10000),    # Holding Registers (4x): 아날로그 출력 (읽기/쓰기) - 온도 데이터 저장
        ir=ModbusSequentialDataBlock(0, [0]*100)       # Input Registers (3x): 아날로그 입력 (읽기전용)
    )
    
    # 서버 컨텍스트 생성 (single=True는 슬레이브 ID 1번만 사용)
    context = ModbusServerContext(slaves=store, single=True)
    
    # 장비 정보 설정 (클라이언트에서 장비 정보 조회 시 반환되는 값들)
    identity = ModbusDeviceIdentification()
    identity.VendorName = 'ThermalCam Simulator'        # 제조사명
    identity.ProductCode = 'TC-SIM-001'                 # 제품 코드
    identity.VendorUrl = 'http://github.com/thermal-sim' # 제조사 URL
    identity.ProductName = 'Thermal Camera Simulator'   # 제품명
    identity.ModelName = 'TC-SIM'                       # 모델명
    identity.MajorMinorRevision = '1.0'                 # 버전 정보
    
    # 온도 시뮬레이터를 별도 스레드에서 시작
    temp_sim = TemperatureSimulator(context)
    sim_thread = threading.Thread(target=temp_sim.simulate_temperature_data)
    sim_thread.daemon = True  # 메인 프로그램 종료 시 함께 종료되도록 설정
    sim_thread.start()        # 스레드 시작
    
    # 서버 정보 출력
    print("=== Modbus TCP 서버 시작 ===")
    print("IP: localhost (127.0.0.1)")
    print("포트: 5020")
    print("슬레이브 ID: 1")
    print("\n📊 데이터 맵 (레지스터 주소):")
    print("- 주소 1000-1004: ROI 1-5 온도 데이터 (0.1도 단위)")
    print("- 주소 2000: 타임스탬프 (초 단위)")
    print("- 주소 2001: 시스템 상태 (1=정상, 0=오류)")
    print("\n🔧 사용법:")
    print("- 다른 터미널에서 modbus_client.py 실행")
    print("- Ctrl+C로 서버 종료")
    print("\n서버 실행 중...")
    
    try:
        # TCP 서버 시작 (최신 버전 방식)
        # localhost:5020 포트에서 클라이언트 연결 대기
        StartTcpServer(
            context=context,
            identity=identity, 
            address=("localhost", 5020)
        )
    except KeyboardInterrupt:
        print("\n\n🛑 서버 종료 중...")
        temp_sim.stop()  # 온도 시뮬레이션 중지
        print("서버가 정상적으로 종료되었습니다.")

if __name__ == "__main__":
    run_server()