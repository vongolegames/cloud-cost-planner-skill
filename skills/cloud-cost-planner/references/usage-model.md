# 사용량 모델

`costlib.derive()`가 MAU 하나에서 아래 값을 계산한다. 각 `catalog` 항목은 이 중 하나를 `driver`로 골라 과금된다.

| driver | 공식 |
|---|---|
| mau | MAU |
| dau | MAU × dau_mau_ratio |
| requests_m | DAU × req_per_dau × 30 ÷ 1,000,000 |
| egress_gb | DAU × req_per_dau × 30 × avg_response_kb ÷ 1,048,576 |
| cdn_gb | DAU × static_kb_per_dau × 30 ÷ 1,048,576 |
| storage_gb | MAU × storage_mb_per_mau ÷ 1024 |
| db_gb | MAU × db_mb_per_mau ÷ 1024 |
| peak_rps | DAU × req_per_dau ÷ 86,400 × peak_factor |
| instances | ceil(peak_rps ÷ rps_per_instance), 최소 min_units, × qty_multiplier |
| fn_gb_s | 월 요청 × fn_ms_per_req ÷ 1000 × fn_mem_gb |
| seats | team_seats |
| concurrent | DAU × concurrent_ratio (피크에 동시에 열린 무거운 세션: 편집 문서, 그림 캔버스, 게임 방) |
| fixed | qty (기본 1) |

`egress_gb`는 API 응답, `cdn_gb`는 이미지·번들 같은 정적 자산이다. 둘을 나누는 이유: CDN 앞단 여부로 공급자가 갈리고 단가 차이가 크다.

스토리지와 DB는 **현재 MAU에 비례하는 스냅샷**으로 본다. 실제로는 누적되므로, 이력이 쌓이는 서비스(채팅 로그, 업로드)는 `storage_mb_per_mau`를 페이즈 기간만큼 늘려 잡고 그 사실을 `traffic_profile_notes`에 적는다.

## 업종별 출발값

실측치가 없을 때만 쓴다. 근거가 약하므로 `traffic_profile_notes`에 "업종 기본값"이라고 적는다.

| 유형 | DAU/MAU | 요청/DAU/일 | 응답 KB | 정적 KB/DAU/일 | 피크 배수 | 스토리지 MB/MAU | DB MB/MAU |
|---|---|---|---|---|---|---|---|
| B2B SaaS 대시보드 | 0.4 | 300 | 20 | 1,500 | 3 | 20 | 5 |
| 커뮤니티·SNS | 0.25 | 400 | 15 | 8,000 (이미지) | 4 | 50 | 3 |
| 커머스 | 0.15 | 150 | 25 | 6,000 | 6 (이벤트) | 2 | 1 |
| 모바일 캐주얼 게임 (API형) | 0.3 | 200 | 5 | 500 | 4 | 0.5 | 0.5 |
| 실시간 게임/채팅 | 0.3 | 2,000 (메시지) | 1 | 500 | 5 | 5 | 2 |
| 콘텐츠·미디어 (동영상 제외) | 0.2 | 80 | 30 | 15,000 | 3 | 1 | 0.5 |
| 사내 도구 | 0.7 | 200 | 20 | 1,000 | 2 | 10 | 5 |

동영상 스트리밍은 전송량이 지배적이므로 `static_kb_per_dau`를 시청 시간 × 비트레이트로 직접 계산한다 (예: 하루 20분 × 2 Mbps ≈ 300,000 KB).

## 인스턴스 처리량

`rps_per_instance`는 스택에 따라 크게 다르다. 근거 없이 쓰지 말고, 사용자에게 부하 테스트 결과가 있는지 묻는다. 없으면 보수적으로:

- 2 vCPU, 일반 CRUD API (Node/Go/JVM): 200~500 RPS
- Python/Ruby 동기 서버: 50~150 RPS
- 무거운 렌더링/SSR: 20~80 RPS
- DB 인스턴스는 RPS보다 연결 수·메모리가 한계인 경우가 많아 `upgrades`로 MAU 구간마다 SKU를 바꾸는 편이 낫다.

## 메모리·세션이 크기를 정하는 서비스

협업 편집, 그림 엔진, 실시간 게임처럼 서버가 세션마다 큰 상태를 메모리에 들고 있으면 RPS가 아니라 **피크 동시 세션 수**가 서버 크기를 정한다. 이럴 때:

1. `concurrent_ratio`를 정한다. 예: 그림 작가 비율 × 하루 작업 시간 비율 × 피크 집중도 × 유휴 해제 지연 배수. 계산 과정을 `traffic_profile_notes`에 적는다.
2. 세션 하나의 메모리와 기본 메모리(OS·DB·프로세스)를 실측하거나 문서에서 가져온다.
3. SKU마다 감당하는 세션 수 = (RAM × 0.75 − 기본 메모리) ÷ 세션 메모리. 0.75는 캐시·여유분.
4. 그 표를 `size_by` 단계로 넣는다. 가장 큰 단계로도 모자라면 산출물에 "용량 초과"가 뜬다 — 그 지점이 단일 서버 구조의 한계이고, 세션 분산(샤딩) 같은 구조 변경이 필요한 MAU다.

상태를 가진 단일 프로세스는 수평 확장이 안 되므로 `instances` 대신 `size_by`로 세로 확장만 모델링한다.

## 증폭비 해석

- 비용 배수 ≪ 사용자 배수: 고정비(플랜 기본료, 상시 인스턴스) 중심. 초기엔 비싸 보여도 커질수록 유리.
- 비용 배수 ≈ 사용자 배수: 요청·전송 단가 중심 (서버리스, egress). 단가 협상·캐시·CDN이 레버.
- 비용 배수 > 사용자 배수: 구간 단가가 올라가거나 SKU가 계단식으로 커지는 경우. 어디서 계단이 생기는지 짚는다.
