# plan.json 형식

전체 예시는 `assets/example-plan.json`. 금액은 모두 USD, 월 기준이다 (`one_time`만 일회성).

```jsonc
{
  "project": {
    "name": "프로젝트 이름",
    "regions": ["KR", "JP"],
    "stack": "Next.js + NestJS + PostgreSQL",
    "requirements": ["must: 이미지 업로드", "nice: 실시간 알림"],
    "budget_monthly_usd": 500,
    "target_mau": 10000,               // 요약·비교 시트의 기준 MAU (없으면 첫 페이즈 MAU)
    "currency": {"display": "KRW", "usd_to_display": 1400}
  },
  "price_as_of": "2026-12-09",

  "traffic_profile": { ... },          // references/usage-model.md의 키. 빠진 키는 기본값
  "traffic_profile_notes": {"req_per_dau": "현재 로그 기준 평균"},

  "catalog": [                          // 기능-가격 쌍. 조사 결과 그대로
    {
      "id": "aws-ec2-t4g-small-seoul",  // 고유 id
      "provider": "AWS",
      "capability": "compute",          // references/capability-taxonomy.md의 키
      "service": "EC2 t4g.small",
      "region": "ap-northeast-2",
      "pricing": {
        "driver": "instances",          // 기본 과금 기준 (config item에서 바꿀 수 있음)
        "base_monthly_usd": 0,          // 사용량과 무관한 기본료
        "unit_price_usd": 15.3,         // driver 단위당 가격 (instances면 대당 월 가격)
        "unit": "대·월",
        "free_units": 0,                // 무료 제공량 (driver 단위)
        "tiers": [                      // 선택. 있으면 unit_price_usd 대신 구간 단가 (up_to는 누적 상한, null = 무한)
          {"up_to": 10240, "price": 0.126},
          {"up_to": null, "price": 0.122}
        ],
        "min_monthly_usd": 0,           // 선택. 최소 과금
        "rps_per_instance": 300         // 선택. instances일 때 이 SKU의 처리량
      },
      "verified": true,                 // 공식 가격 페이지/API에서 직접 확인했을 때만 true
      "source": "https://...",          // 그 숫자가 적힌 공식 페이지/API URL (블로그·비교 사이트 불가)
      "as_of": "2026-12-09",            // 확인 날짜
      "price_quote": "t4g.small $0.0208 per Hour",  // 페이지 문구 그대로. 네 필드 중 하나라도 없으면 산출물 생성이 멈춘다
      "notes": "온디맨드, 리눅스. 원가 ¥xxx → 환율 150"
    }
  ],

  "configs": [                          // 보통 3개: lowest / performance / budget
    {
      "id": "lowest",
      "label": "최저 비용",
      "topology": "단일 클라우드",       // 또는 "멀티 클라우드"
      "summary": "한 줄 요약 (카드에 표시)",
      "rationale": "왜 이렇게 골랐는지 (상세 시트·구성도 아래 표시)",
      "items": [
        {
          "catalog_id": "aws-ec2-t4g-small-seoul",
          "role": "API 서버",            // 구성도·상세 시트에 표시
          "driver": "instances",         // 선택. catalog의 driver 덮어쓰기
          "qty": 1,                      // driver가 fixed일 때 수량
          "qty_multiplier": 2,           // 선택. 멀티 AZ 등 배수
          "min_units": 1, "max_units": 20,  // instances 하한/상한
          "rps_per_instance": 300,       // 선택. 덮어쓰기
          "upgrades": [                  // 선택. MAU가 커지면 SKU 교체
            {"from_mau": 100000, "catalog_id": "aws-ec2-t4g-large-seoul"}
          ],
          "size_by": {                   // 선택. 사용량 기준 SKU 선택 (upgrades보다 우선). 마지막 단계도 넘으면 '용량 초과' 표시
            "basis": "concurrent",       // derive() 값 아무거나: concurrent, peak_rps, db_gb ...
            "steps": [{"up_to": 2, "catalog_id": "ls-2gb"}, {"up_to": 7, "catalog_id": "ls-4gb"}]
          }
        }
      ],
      "mermaid": "flowchart LR ..."      // 선택. 자동 구성도 대신 직접 그린 것
    }
  ],

  "decision": {
    "topology": "단일 클라우드 권장",
    "rationale": "근거",
    "recommended_config": "budget",
    "recommendation": "추천 이유 한두 문장"
  },

  "phases": [
    {"id": "mvp", "label": "MVP", "kind": "mvp", "config": "lowest", "mau": 3000, "months": 6,
     "one_time": [{"label": "초기 셋업 인력", "usd": 2000}], "notes": ""},
    {"id": "migrate", "label": "온프레미스 이관", "kind": "migration", "config": "budget", "mau": 20000, "months": 12,
     "onprem_monthly_usd": 1800,       // 현재 온프레미스 월 운영비 → 절감액·회수 기간 계산
     "one_time": [{"label": "데이터 전송", "usd": 300}, {"label": "병행 운영 2개월", "usd": 3600}]},
    {"id": "scale", "label": "고도화", "kind": "scale", "config": "performance", "mau": 200000, "months": 12}
  ],

  "scale_tiers": [1000, 10000, 100000, 1000000],
  "caveats": ["요약 시트 하단에 표시할 주의 사항"]
}
```

## 검증

`costlib.load_plan()`이 없는 `catalog_id`, 잘못된 `driver`, 없는 `config`를 잡고, `build_*` 스크립트는 공식 단가 확인 네 필드(verified·source·as_of·price_quote)가 빠진 항목이 있으면 멈춘다 (`--draft`로만 우회, 산출물에 초안 표시). 산출물을 만들기 전에 `python3 scripts/costlib.py plan.json`으로 먼저 돌려본다.
