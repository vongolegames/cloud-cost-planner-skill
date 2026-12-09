# 기능 분류와 과금 기준

`catalog[].capability`에는 아래 키를 쓴다. 구성도는 이 키로 위치를 정한다 (엣지 → 앱 → 데이터, 운영은 점선).

| 키 | 위치 | 무엇 | 흔한 과금 기준 (`driver`) | 놓치기 쉬운 것 |
|---|---|---|---|---|
| dns | 엣지 | 도메인, DNS | fixed (호스팅 영역), requests_m (쿼리) | 도메인 등록비(연) |
| cdn | 엣지 | 정적 자산·캐시 전송 | cdn_gb | 리전별 단가 차이, 요청 수 과금 |
| waf | 엣지 | 방화벽, 봇·DDoS | fixed + requests_m | 규칙 수 과금 |
| edge | 엣지 | 엣지 함수 (Workers 등) | requests_m, fn_gb_s | CPU 시간 |
| lb | 엣지 | 로드밸런서 | fixed(시간) + egress_gb/LCU | 상시 시간 과금이라 MVP에서 비중 큼 |
| compute | 앱 | VM/VPS | instances | 퍼블릭 IP, 디스크(별도 항목), 예약 할인 |
| container | 앱 | ECS/Cloud Run/Container Apps/Fly | instances 또는 requests_m + fn_gb_s | 최소 인스턴스 유지비 |
| serverless | 앱 | Lambda/Functions | requests_m + fn_gb_s | 콜드스타트 완화용 프로비저닝 비용 |
| api_gateway | 앱 | API Gateway | requests_m | 요청 단가가 함수보다 비쌀 때가 많음 |
| baas | 앱 | Supabase/Firebase 플랜 | fixed (+ mau 초과) | 플랜 기본료가 사실상 하한 |
| db | 데이터 | 관리형 RDB/NoSQL | instances(fixed) + db_gb | 복제본·멀티 AZ는 ×2, 백업 스토리지, IOPS |
| cache | 데이터 | Redis/Memcached | fixed 또는 requests_m | 노드 상시 과금 |
| storage | 데이터 | 오브젝트 스토리지 | storage_gb (+ requests_m) | 요청 수 과금, 저장소 클래스 |
| queue | 데이터 | 큐·스트림 | requests_m | |
| search | 데이터 | 검색 엔진 | instances/fixed | 최소 노드 크기 |
| auth | 데이터 | 인증 | mau | MAU 단가가 규모 증폭을 주도하기도 함 |
| ai | 데이터 | LLM/임베딩/추론 | requests_m 또는 별도 토큰 환산 | 토큰 단가 × 요청당 토큰을 `unit_price_usd`에 녹여 넣는다 |
| email | 데이터 | 메일 발송 | requests_m (발송 수) | |
| realtime | 데이터 | WebSocket/Realtime | mau 또는 동시 접속 | 동시 접속 상한 |
| backup | 데이터 | 백업·스냅샷 | storage_gb | 보존 기간 |
| egress | 데이터 | 인터넷 전송 (공급자 공통) | egress_gb | 하이퍼스케일러는 이게 규모 증폭의 주범 |
| network | 운영 | NAT, 공급자 간 전송, 전용선 | fixed + egress_gb | 멀티 클라우드면 반드시 넣는다 |
| ci_cd | 운영 | CI 분, 아티팩트 | fixed 또는 seats | OS 배수 |
| registry | 운영 | 컨테이너 레지스트리 | storage_gb | |
| monitoring | 운영 | 로그·메트릭·APM | fixed 또는 egress_gb에 비례한 로그 GB | 로그 수집 GB 과금 |
| support | 운영 | 지원 플랜 | fixed 또는 사용액 % | % 과금이면 근사치로 fixed |
| ops | 운영 | 운영 인력 시간 (선택) | fixed | 멀티 클라우드·자체 운영 비교 시 |
| migration | 운영 | 이관 도구·전용선 (월 과금분) | fixed | 일회성은 `phases[].one_time`에 |

새 기능이 필요하면 키를 추가해도 된다. 구성도에서는 위 네 범주에 없는 키가 데이터 쪽에 붙지 않으니, 가능하면 기존 키를 쓴다.
