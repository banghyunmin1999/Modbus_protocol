#!/usr/bin/env python3
"""
Modbus TCP 클라이언트
실제 업무에서 SITCMS 프로그램과 통신하는 것처럼
서버(가상 열화상 카메라)에서 실시간 온도 데이터를 읽어오는 예제
"""

# Modbus 클라이언트 라이브러리 (최신 버전)
from pymodbus.client import ModbusTcpClient  # TCP 클라이언트
import time  # 시간 지연 및 측정
import sys   # 시스템 관련 함수

class ThermalCameraClient:
    """
    열화상 카메라(또는 SITCMS)와 Modbus TCP로 통신하는 클라이언트 클래스
    실제 업무에서는 이 클래스를 사용해서 카메라 데이터를 받아올 수 있음
    """
    
    def __init__(self, host='localhost', port=5020):
        """
        클라이언트 초기화
        Args:
            host: 서버 IP 주소 (실제로는 SITCMS가 실행되는 컴퓨터 IP)
            port: 서버 포트 번호 (실제로는 SITCMS에서 설정한 Modbus 포트)
        """
        self.host = host  # 서버 IP 저장
        self.port = port  # 서버 포트 저장
        self.client = ModbusTcpClient(host, port=port)  # Modbus TCP 클라이언트 객체 생성
        self.connected = False  # 연결 상태 플래그
        
    def connect(self):
        """
        Modbus 서버(SITCMS)에 연결
        Returns:
            bool: 연결 성공 시 True, 실패 시 False
        """
        try:
            # 서버에 TCP 연결 시도
            self.connected = self.client.connect()
            
            if self.connected:
                print(f"✅ Modbus 서버 연결 성공!")
                print(f"   서버 주소: {self.host}:{self.port}")
                return True
            else:
                print("❌ 연결 실패 - 서버가 실행 중인지 확인하세요")
                return False
                
        except Exception as e:
            print(f"❌ 연결 오류: {e}")
            print("   서버 IP와 포트를 확인하세요")
            return False
    
    def read_roi_temperatures(self):
        """
        ROI(관심영역) 온도 데이터 읽기
        실제 업무에서는 이 함수로 카메라의 각 ROI 온도를 실시간으로 받아옴
        
        Returns:
            list: ROI 1-5의 온도 리스트 (단위: 섭씨), 실패 시 None
        """
        try:
            # Modbus Function Code 03: Read Holding Registers
            # - 시작 주소: 1000 (ROI 1 온도)
            # - 읽을 개수: 5개 (ROI 1~5)
            # - unit=1: 슬레이브 ID (장비 식별 번호)
            result = self.client.read_holding_registers(1000, 5, unit=1)
            
            # 통신 오류 체크
            if result.isError():
                print(f"❌ 데이터 읽기 오류: {result}")
                return None
            
            # 받아온 데이터 변환
            # 서버에서는 0.1도 단위로 저장 (250 = 25.0도)
            # 실제 온도로 변환: 레지스터 값 ÷ 10
            temperatures = [reg / 10.0 for reg in result.registers]
            
            return temperatures
            
        except Exception as e:
            print(f"❌ 통신 오류: {e}")
            print("   네트워크 연결이나 서버 상태를 확인하세요")
            return None
    
    def read_system_status(self):
        """
        시스템 상태 정보 읽기
        카메라나 SITCMS의 동작 상태와 타임스탬프를 확인
        
        Returns:
            tuple: (타임스탬프, 시스템상태) 또는 (None, None) if 실패
        """
        try:
            # 주소 2000-2001에서 2개 레지스터 읽기
            # 2000: 타임스탬프, 2001: 시스템 상태
            result = self.client.read_holding_registers(2000, 2, unit=1)
            
            if result.isError():
                return None, None
            
            timestamp = result.registers[0]  # 타임스탬프 (초 단위)
            status = result.registers[1]     # 시스템 상태 (1=정상, 0=오류)
            
            return timestamp, status
            
        except Exception as e:
            # 오류 발생 시 조용히 None 반환 (상태 정보는 필수가 아니므로)
            return None, None
    
    def write_roi_setting(self, roi_id, x, y, width, height):
        """
        ROI(관심영역) 설정 쓰기 예제
        실제로는 SITCMS에서 ROI 위치와 크기를 설정할 때 사용
        
        Args:
            roi_id: ROI 번호 (1-5)
            x, y: ROI 시작 좌표 (픽셀)
            width, height: ROI 크기 (픽셀)
            
        Returns:
            bool: 설정 성공 시 True, 실패 시 False
        """
        try:
            # ROI 설정 데이터를 저장할 레지스터 주소 계산
            # ROI 1: 3000-3003, ROI 2: 3004-3007, ...
            # 각 ROI당 4개 레지스터 사용 (x, y, width, height)
            base_addr = 3000 + (roi_id * 4)
            values = [x, y, width, height]  # 설정할 값들
            
            # Modbus Function Code 16: Write Multiple Registers
            # 여러 개의 레지스터에 한 번에 데이터 쓰기
            result = self.client.write_multiple_registers(base_addr, values, unit=1)
            
            # 쓰기 결과 확인
            if result.isError():
                print(f"❌ ROI 설정 쓰기 오류: {result}")
                return False
            
            print(f"✅ ROI {roi_id} 설정 완료:")
            print(f"   위치: ({x}, {y})")
            print(f"   크기: {width} x {height} 픽셀")
            return True
            
        except Exception as e:
            print(f"❌ ROI 설정 오류: {e}")
            return False
    
    def monitor_realtime(self):
        """
        실시간 온도 모니터링
        실제 업무에서는 이런 식으로 카메라 데이터를 계속 받아와서
        온도 변화를 모니터링하거나 로그를 저장할 수 있음
        """
        print("\n🔥 === 실시간 온도 모니터링 시작 ===")
        print("📊 1초마다 ROI 온도 데이터를 업데이트합니다")
        print("⏹️  Ctrl+C로 모니터링 종료\n")
        
        try:
            while True:
                # 온도 데이터와 시스템 상태를 동시에 읽기
                temps = self.read_roi_temperatures()
                timestamp, status = self.read_system_status()
                
                if temps:  # 온도 데이터를 성공적으로 읽었을 때
                    # 한 줄에 모든 정보 출력 (\r로 이전 줄 덮어쓰기)
                    status_text = '🟢정상' if status == 1 else '🔴오류'
                    print(f"\r⏰ {timestamp:5d}초 | {status_text} | ", end="")
                    
                    # 각 ROI의 온도 출력
                    for i, temp in enumerate(temps):
                        # 온도에 따라 이모지 표시 (시각적 효과)
                        if temp > 30:
                            emoji = "🔥"
                        elif temp > 20:
                            emoji = "🌡️"
                        else:
                            emoji = "❄️"
                        print(f"ROI{i+1}: {temp:5.1f}°C{emoji} ", end="")
                    
                    print("", end="", flush=True)  # 출력 버퍼 강제 플러시
                    
                else:  # 데이터 읽기 실패
                    print("\r❌ 데이터 읽기 실패 - 서버 연결을 확인하세요", end="", flush=True)
                
                time.sleep(1)  # 1초 대기 후 다음 읽기
                
        except KeyboardInterrupt:
            print("\n\n🛑 실시간 모니터링을 종료합니다")
            print("모니터링 데이터를 파일로 저장하려면 추가 기능을 구현하세요")
    
    def disconnect(self):
        """
        Modbus 서버와의 연결 해제
        프로그램 종료 시 반드시 호출해서 리소스 정리
        """
        if self.connected:
            self.client.close()  # TCP 연결 종료
            self.connected = False
            print("🔌 Modbus 서버 연결이 해제되었습니다")

def main():
    """
    메인 함수 - 사용자 인터페이스 제공
    실제 업무에서는 이 부분을 GUI나 웹 인터페이스로 대체할 수 있음
    """
    print("🚀 Modbus 열화상 카메라 클라이언트 시작")
    print("📡 서버에 연결 중...")
    
    # 클라이언트 객체 생성 (실제로는 SITCMS IP와 포트 사용)
    client = ThermalCameraClient()
    
    # 서버 연결 시도
    if not client.connect():
        print("\n❌ 서버 연결 실패!")
        print("해결 방법:")
        print("1. modbus_server.py가 실행 중인지 확인")
        print("2. 방화벽이 5020 포트를 차단하지 않는지 확인")
        print("3. 서버 IP와 포트 번호가 올바른지 확인")
        return
    
    try:
        # 메인 메뉴 루프
        while True:
            print("\n" + "="*50)
            print("🎛️  Modbus 클라이언트 제어 메뉴")
            print("="*50)
            print("1. 🔥 실시간 온도 모니터링 (연속)")
            print("2. 📊 현재 온도 한 번 읽기")
            print("3. ⚙️  ROI 설정 예제")
            print("4. 🚪 프로그램 종료")
            print("="*50)
            
            choice = input("\n👉 메뉴 선택 (1-4): ").strip()
            
            if choice == '1':
                # 실시간 모니터링 (실제 업무에서 가장 많이 사용)
                client.monitor_realtime()
            
            elif choice == '2':
                # 단발성 온도 읽기
                print("\n📡 온도 데이터 읽는 중...")
                temps = client.read_roi_temperatures()
                
                if temps:
                    print("\n🌡️  현재 ROI 온도:")
                    print("-" * 30)
                    for i, temp in enumerate(temps):
                        # 온도 범위에 따른 상태 표시
                        if temp > 35:
                            status = "🔥 과열"
                        elif temp > 25:
                            status = "🌡️  정상"
                        else:
                            status = "❄️  저온"
                        print(f"  ROI {i+1}: {temp:6.1f}°C  {status}")
                    print("-" * 30)
                else:
                    print("❌ 온도 데이터 읽기 실패")
            
            elif choice == '3':
                # ROI 설정 예제 (실제로는 카메라 화면에서 마우스로 영역 선택)
                print("\n⚙️  ROI 설정 예제")
                print("실제 SITCMS에서는 화면에서 마우스로 영역을 선택합니다")
                print("여기서는 예제 좌표를 사용합니다")
                
                # 예제 ROI 설정: 화면 중앙에 50x50 픽셀 영역
                success = client.write_roi_setting(
                    roi_id=1,      # ROI 번호
                    x=100,         # 시작 X 좌표
                    y=100,         # 시작 Y 좌표  
                    width=50,      # 가로 크기
                    height=50      # 세로 크기
                )
                
                if success:
                    print("💡 실제 업무에서는 이런 식으로 ROI를 동적으로 설정할 수 있습니다")
            
            elif choice == '4':
                print("\n👋 프로그램을 종료합니다")
                break
            
            else:
                print("❌ 잘못된 선택입니다. 1-4 중에서 선택하세요")
    
    except Exception as e:
        print(f"\n❌ 예상치 못한 오류 발생: {e}")
        print("프로그램을 재시작해보세요")
    
    finally:
        # 프로그램 종료 시 반드시 연결 해제
        client.disconnect()
        print("🔚 프로그램이 정상적으로 종료되었습니다")

if __name__ == "__main__":
    main()