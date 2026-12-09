# cloud-cost-planner

Claude skill that compares cloud providers using **official price lists only**, proposes lowest-cost / best-performance / budget-fit setups (single or multi-cloud), and reports how costs change by project phase and by MAU — as an Excel workbook, Mermaid architecture diagrams and an HTML dashboard. The skill's instructions are written in Korean.

---

서비스 지역·요구 사항·스택·예산을 받아 여러 클라우드의 **기능-가격 쌍을 공식 가격표에서 조사**하고, 단일/멀티 클라우드를 정한 뒤 세 구성안(최저 비용·최고 성능·예산 적정)을 비용 구조와 함께 제안하는 스킬입니다.

## 무엇을 하나

1. 입력 받기: 서비스 지역, 요구 사항, 스택, 예산, 페이즈(MVP·이관·고도화), 예상 DAU/MAU, 현행 인프라
2. 요구 사항을 과금 단위가 있는 기능으로 분해 (NAT·백업·로그처럼 놓치기 쉬운 항목 포함)
3. 지역·규제로 후보 공급자 거르기 (중국 본토 ICP, 한국 공공 CSAP 등)
4. **공식 가격 페이지·공식 가격 API에서 단가 확인** — 항목마다 출처 URL, 확인 날짜, 가격표 원문 인용을 남긴다
5. MAU 하나에서 요청·전송·스토리지·피크 RPS·동시 세션을 계산하는 사용량 모델
6. 현행(있으면) + 세 구성안, 단일/멀티 결정과 근거
7. 페이즈별 비용, MAU 구간별 증폭비, 예산 초과 MAU, **용량 한계 MAU**
8. 엑셀 통합 문서 + 구성도 + 대시보드

다루는 공급자: AWS, Azure, GCP, Oracle, Cloudflare, Vercel, Netlify, Fly.io, Render, Railway, Supabase, Firebase, Neon, PlanetScale, MongoDB Atlas, Upstash, GitHub, Tencent, Alibaba, GMO/ConoHa, Sakura, Naver Cloud, NHN Cloud, KT Cloud, Hetzner, DigitalOcean, Vultr, Linode. 목록은 [providers.md](skills/cloud-cost-planner/references/providers.md)에서 늘릴 수 있습니다.

## 공식 단가 확인은 필수

`catalog`의 모든 항목에 `verified: true`, 공식 `source` URL, `as_of`, `price_quote`(가격표 문구 그대로)가 있어야 산출물이 만들어집니다. 하나라도 빠지면 스크립트가 빠진 항목을 보여주고 멈춥니다. 내부 검토용 초안은 `--draft`로만 만들 수 있고, 그때는 모든 산출물에 "초안·단가 미확인"이 표시됩니다.

## 설치

### Claude Code — 플러그인 마켓플레이스

이 폴더를 GitHub 저장소로 올린 뒤:

```text
/plugin marketplace add vongolegames/cloud-cost-planner-skill
/plugin install cloud-cost-planner@cloud-cost-planner
```

### Claude Code — 스킬 폴더에 직접

```bash
cp -R skills/cloud-cost-planner ~/.claude/skills/
```

### claude.ai

[`dist/cloud-cost-planner.skill`](dist/)을 내려받아 스킬 관리 화면에서 올립니다. 파일은 `tools/package.sh`로 만듭니다.

## 사용

```text
한국 대상 웹툰 앱 MVP야. Next.js + NestJS + PostgreSQL, 월 예산 30만 원, 1년 뒤 MAU 5만 예상.
클라우드 구성이랑 비용 정리해줘. 엑셀로.
```

"서버비 얼마나 나와", "AWS vs Cloudflare", "MAU 늘면 비용", "이관 비용" 같은 요청에서도 동작합니다. 표현에 쓸 스킬(`xlsx`, `dataviz`, `pptx` 등)을 지정하면 계산 결과는 그대로 두고 표현만 그 스킬에 맡깁니다.

## 산출물

| 파일 | 내용 |
|---|---|
| `*.xlsx` | 요약 · 구성안 비교 · 구성안별 상세 · 페이즈별 비용(누적 막대) · 규모별 비용(증폭비, 1천 명당 비용, 로그 곡선, 예산 초과·용량 한계 MAU) · 기능-비용 페어 · 가정·출처. 요약의 환율 셀을 바꾸면 원화 열이 다시 계산됩니다 |
| `architecture-<구성안>.mmd` | 공급자별로 묶은 구성도 (Mermaid) |
| `dashboard.html` | 카드 요약 · 구성도 탭 · 페이즈 누적 막대 · MAU 비용 곡선 (구성도는 Mermaid CDN으로 그림) |

## 요구 사항

- Python 3.10 이상
- 엑셀 생성: `uv`(스크립트에 의존성 선언됨) 또는 `pip install openpyxl`
- 계산(`costlib.py`)과 구성도(`build_diagrams.py`)는 표준 라이브러리만 씁니다
- 가격 조사에는 웹 검색·페치 도구가 있는 에이전트 환경이 필요합니다

## 구조

```text
.claude-plugin/          plugin.json, marketplace.json
skills/cloud-cost-planner/
  SKILL.md               워크플로
  references/            공급자 목록, 기능 분류, 사용량 모델, plan.json 형식
  scripts/               costlib.py(계산), build_workbook.py(엑셀), build_diagrams.py(구성도·대시보드)
  assets/example-plan.json   형식 예시 (단가는 임의 값이라 --draft로만 빌드됨)
tests/                   python3 -m unittest
tools/package.sh         검증 + 테스트 + dist/cloud-cost-planner.skill 생성
```

## 개발

```bash
python3 -m unittest discover -s tests -v
tools/package.sh
claude plugin validate .
```

## 한계

| 하는 것 | 보장하지 않는 것 |
|---|---|
| 모든 단가를 공식 출처·날짜·원문 인용과 함께 기록 | 조사 이후의 가격 변경, 세금, 개별 계약·약정 할인 |
| 가정(트래픽 프로필)을 산출물에 근거와 함께 표시 | 가정의 정확성 — 실측치로 바꿔야 합니다 |
| 용량 한계 MAU로 '싸지만 감당 못 하는' 구성을 드러냄 | 성능 수치(처리량·세션 메모리)는 부하 테스트로 확인해야 합니다 |
| 규제·지역 체크리스트 제시 | 법률 자문 |

## 라이선스

MIT — [LICENSE](LICENSE)
