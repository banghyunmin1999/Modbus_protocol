#!/usr/bin/env python3
"""
Master-Slave 개념을 쉽게 이해하기 위한 예제
실제 공장 상황을 시뮬레이션
"""

import time

class FactoryMaster:
    """
    공장 중앙 제어실 (Master)
    - 모든 장비에게 명령을 내리고 상태를 확인
    - 언제, 누구에게, 무엇을 물어볼지 결정
    """
    
    def __init__(self):
        self.slaves = {}  # 연결된 장비들
        
    def add_slave(self, slave_id, slave_device):
        """장비 등록"""
        self.slaves[slave_id] = slave_device
        print(f"📡 장비 {slave_id} 등록: {slave_device.name}")
    
    def request_data(self, slave_id, data_type):
        """특정 장비에게 데이터 요청 (Master가 주도)"""
        if slave_id in self.slaves:
            print(f"🎯 Master → Slave {slave_id}: '{data_type} 알려줘'")
            response = self.slaves[slave_id].respond_to_master(data_type)
            print(f"📨 Slave {slave_id} → Master: '{response}'")
            return response
        else:
            print(f"❌ 장비 {slave_id}를 찾을 수 없음")
            return None
    
    def send_command(self, slave_id, command):
        """특정 장비에게 명령 전송"""
        if slave_id in self.slaves:
            print(f"📢 Master → Slave {slave_id}: '{command}'")
            result = self.slaves[slave_id].execute_command(command)
            print(f"✅ Slave {slave_id}: {result}")
            return result
        else:
            print(f"❌ 장비 {slave_id}를 찾을 수 없음")
            return False

class TemperatureSensor:
    """
    온도 센서 (Slave)
    - Master의 요청에만 응답
    - 스스로는 데이터를 보내지 않음
    """
    
    def __init__(self, location):
        self.name = f"온도센서({location})"
        self.temperature = 25.0
        self.location = location
    
    def respond_to_master(self, request):
        """Master의 요청에 응답 (Slave는 수동적)"""
        if request == "온도":
            # 실제로는 센서에서 온도 측정
            self.temperature += (time.time() % 10 - 5) * 0.1  # 가상 온도 변화
            return f"{self.temperature:.1f}°C"
        elif request == "상태":
            return "정상"
        else:
            return "알 수 없는 요청"
    
    def execute_command(self, command):
        """Master의 명령 실행"""
        if command == "리셋":
            self.temperature = 25.0
            return "온도 센서 리셋 완료"
        else:
            return "지원하지 않는 명령"

class Motor:
    """
    모터 (Slave)
    - Master의 명령에만 반응
    - 상태 정보는 요청받을 때만 전송
    """
    
    def __init__(self, motor_id):
        self.name = f"모터{motor_id}"
        self.running = False
        self.speed = 0
    
    def respond_to_master(self, request):
        """Master의 요청에 응답"""
        if request == "상태":
            status = "동작중" if self.running else "정지"
            return f"{status}, 속도: {self.speed}RPM"
        elif request == "속도":
            return f"{self.speed}RPM"
        else:
            return "알 수 없는 요청"
    
    def execute_command(self, command):
        """Master의 명령 실행"""
        if command == "시작":
            self.running = True
            self.speed = 1500
            return "모터 시작됨"
        elif command == "정지":
            self.running = False
            self.speed = 0
            return "모터 정지됨"
        elif command.startswith("속도"):
            try:
                speed = int(command.split()[1])
                self.speed = speed
                return f"속도를 {speed}RPM으로 설정"
            except:
                return "잘못된 속도 명령"
        else:
            return "지원하지 않는 명령"

def demonstrate_master_slave():
    """Master-Slave 통신 시연"""
    
    print("🏭 === 공장 자동화 시스템 시작 ===\n")
    
    # Master (중앙 제어실) 생성
    factory_master = FactoryMaster()
    
    # Slave 장비들 생성
    temp_sensor1 = TemperatureSensor("보일러실")
    temp_sensor2 = TemperatureSensor("냉각실")
    motor1 = Motor("A1")
    motor2 = Motor("B2")
    
    # Master에 Slave 등록
    factory_master.add_slave(1, temp_sensor1)
    factory_master.add_slave(2, temp_sensor2)
    factory_master.add_slave(3, motor1)
    factory_master.add_slave(4, motor2)
    
    print("\n" + "="*60)
    print("🎮 Master-Slave 통신 시연")
    print("="*60)
    
    # 시나리오 1: 온도 모니터링
    print("\n📊 1단계: 온도 센서 상태 확인")
    print("-" * 40)
    factory_master.request_data(1, "온도")
    factory_master.request_data(2, "온도")
    factory_master.request_data(1, "상태")
    
    time.sleep(1)
    
    # 시나리오 2: 모터 제어
    print("\n🔧 2단계: 모터 제어")
    print("-" * 40)
    factory_master.request_data(3, "상태")  # 현재 상태 확인
    factory_master.send_command(3, "시작")   # 모터 시작
    factory_master.request_data(3, "상태")  # 시작 후 상태 확인
    
    time.sleep(1)
    
    # 시나리오 3: 복합 제어
    print("\n⚙️ 3단계: 복합 제어 (온도에 따른 모터 제어)")
    print("-" * 40)
    
    # 온도 확인
    temp_response = factory_master.request_data(1, "온도")
    temp_value = float(temp_response.replace("°C", ""))
    
    # 온도에 따른 자동 제어
    if temp_value > 25:
        print(f"🔥 온도가 높음 ({temp_value}°C) → 냉각 모터 시작")
        factory_master.send_command(4, "시작")
        factory_master.send_command(4, "속도 2000")
    else:
        print(f"❄️ 온도가 적정 ({temp_value}°C) → 모터 정지")
        factory_master.send_command(4, "정지")
    
    print("\n" + "="*60)
    print("💡 Master-Slave의 핵심 포인트:")
    print("="*60)
    print("✅ Master만 통신을 시작함 (주도권)")
    print("✅ Slave는 요청받을 때만 응답 (수동적)")
    print("✅ 충돌 없는 질서있는 통신")
    print("✅ 중앙에서 모든 장비 통합 관리")
    print("✅ 필요한 데이터만 효율적으로 수집")

if __name__ == "__main__":
    demonstrate_master_slave()