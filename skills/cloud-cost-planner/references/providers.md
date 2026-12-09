# 공급자 목록

URL은 출발점이다. 페이지 구조가 바뀌었으면 "<공급자> <서비스> pricing <리전>"으로 검색한다. 여기 적힌 특징은 선택을 돕는 경향이지 가격이 아니다 — 가격은 매번 확인한다.

## 목차
- 범용 하이퍼스케일러: AWS, Azure, GCP, Oracle
- 엣지·개발자 플랫폼: Cloudflare, Vercel, Netlify, Fly.io, Render, Railway
- BaaS·관리형 DB: Supabase, Firebase, Neon, PlanetScale, MongoDB Atlas, Upstash
- 개발 도구: GitHub
- 아시아 지역: Tencent, Alibaba, GMO/ConoHa, Sakura, Naver Cloud, NHN Cloud, KT Cloud
- 저가 VPS: Hetzner, DigitalOcean, Vultr, Linode(Akamai)
- 지역·규제 체크리스트

## 범용 하이퍼스케일러

| 공급자 | 가격 출처 | 강점 | 비용 함정 |
|---|---|---|---|
| AWS | https://aws.amazon.com/pricing/ · 계산기 https://calculator.aws/ · Price List API(bulk JSON, 인증 불필요) https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/index.json | 서비스 폭, 서울·도쿄·오사카 리전, 관리형 서비스 성숙도 | 인터넷 egress, NAT Gateway(시간+GB), 퍼블릭 IPv4 시간 과금, CloudWatch 로그, 리전 간 전송. Free Tier는 계정 생성 시점 정책에 따라 다름 |
| Azure | https://azure.microsoft.com/pricing/ · Retail Prices API(인증 불필요) `https://prices.azure.com/api/retail/prices?$filter=serviceName eq 'Virtual Machines' and armRegionName eq 'koreacentral'` | Microsoft 365/Entra 연동, 한국 중부·남부 리전, 기업 계약 할인 | egress, 관리형 디스크 티어, 로그 분석 GB 과금 |
| GCP | https://cloud.google.com/pricing · 계산기 https://cloud.google.com/products/calculator · Cloud Billing Catalog API(API 키 필요) | Cloud Run(요청 단위), BigQuery, 지속 사용 할인, 서울 리전 | Premium 네트워크 티어 egress, Cloud NAT, 로깅 |
| Oracle (OCI) | https://www.oracle.com/cloud/price-list/ · https://www.oracle.com/cloud/costestimator.html | 넉넉한 Always Free, egress 무료량이 큼, 춘천·서울 리전 | 무료 인스턴스 회수 정책, 서비스 생태계가 좁음 |

## 엣지·개발자 플랫폼

| 공급자 | 가격 출처 | 강점 | 비용 함정 |
|---|---|---|---|
| Cloudflare | 요금제 https://www.cloudflare.com/plans/ · Workers https://developers.cloudflare.com/workers/platform/pricing/ · R2 https://developers.cloudflare.com/r2/pricing/ · D1 https://developers.cloudflare.com/d1/platform/pricing/ · KV/Queues/Durable Objects는 각 제품 docs의 pricing | CDN·DNS·WAF 기본 제공, R2 egress 무료, Workers 요청 단위 과금, 글로벌 엣지 | Workers 유료 플랜 기본료, CPU 시간 과금, 대용량 동영상/비HTML 트래픽 정책, 일부 기능은 Pro/Business 플랜 필요. 사용자가 Cloudflare 제품 선택을 깊게 물으면 `cloudflare` 스킬을 함께 쓴다 |
| Vercel | https://vercel.com/pricing | Next.js 배포 경험, 프리뷰 배포 | 좌석 과금, 대역폭·함수 실행 초과 요금, 이미지 최적화 과금 |
| Netlify | https://www.netlify.com/pricing/ | 정적 사이트, 폼/아이덴티티 | 대역폭·빌드 분 초과 |
| Fly.io | https://fly.io/docs/about/pricing/ | 컨테이너를 여러 지역에 가깝게, 도쿄 등 | 볼륨·IPv4·egress 별도 |
| Render / Railway | https://render.com/pricing · https://railway.com/pricing | 간단한 PaaS | 인스턴스 상시 과금, 리전 선택 폭 좁음 |

## BaaS·관리형 DB

| 공급자 | 가격 출처 | 강점 | 비용 함정 |
|---|---|---|---|
| Supabase | https://supabase.com/pricing | Postgres + Auth + Storage + Realtime + Edge Functions 한 번에, 서울 리전 | 플랜 기본료 + 컴퓨트 애드온(인스턴스 크기), MAU 초과, egress·스토리지 초과, 프로젝트별 과금 |
| Firebase | https://firebase.google.com/pricing | 모바일 SDK, Auth, FCM | Firestore 읽기/쓰기 횟수 과금이 MAU와 함께 급증 |
| Neon | https://neon.com/pricing | 서버리스 Postgres, 브랜칭, 유휴 시 0으로 스케일 | 컴퓨트 시간·스토리지 |
| PlanetScale | https://planetscale.com/pricing | MySQL(Vitess)/Postgres 관리형 | 플랜 최저가 |
| MongoDB Atlas | https://www.mongodb.com/pricing | 문서 DB 관리형 | 클러스터 티어 계단식 |
| Upstash | https://upstash.com/pricing | 요청 단위 Redis/Kafka/QStash | 요청 수 많으면 고정 플랜이 쌈 |

## 개발 도구

| 공급자 | 가격 출처 | 강점 | 비용 함정 |
|---|---|---|---|
| GitHub | https://github.com/pricing · Actions/Packages/Codespaces 과금은 GitHub Docs의 "billing" 문서 (검색: "GitHub Actions billing minutes") | 좌석 + Actions 분 + 스토리지, Pages(정적) | OS별 분 배수(macOS가 훨씬 비쌈), 대형 러너, 아티팩트 스토리지, Codespaces 코어 시간 |

## 아시아 지역

| 공급자 | 가격 출처 | 강점 | 비용 함정 |
|---|---|---|---|
| Tencent Cloud | 국제 https://www.tencentcloud.com/pricing · 중국 https://cloud.tencent.com/ (각 제품 "购买指南/计费") | 중국 본토·홍콩·서울·도쿄 리전, 게임 서비스(GME, 게임 서버) | 본토 호스팅은 ICP 비안 필수, 본토↔해외 회선 품질, 국제/중국 사이트 가격 상이 |
| Alibaba Cloud | https://www.alibabacloud.com/pricing | 중국 본토 최대, 국제 리전 | ICP, 국제/중국 계정 분리 |
| GMO (ConoHa 등) | ConoHa VPS https://www.conoha.jp/vps/pricing/ · 그 밖의 GMO 클라우드 제품은 "GMO クラウド 料金", "ConoHa WING 料金", "GMO GPUクラウド 料金"으로 검색 | 일본 내 저가 VPS, 엔화 정액, 일본 결제·지원 | 엔화 가격 → 환율 반영 필요, 관리형 서비스 폭 좁음 |
| Sakura Internet | https://cloud.sakura.ad.jp/ (料金) | 일본 국내 데이터, 정부 클라우드 인정 | 엔화, 관리형 서비스 폭 |
| Naver Cloud (NCP) | https://www.ncloud.com/charge/price | 한국 공공(CSAP), 한국어 지원, 국내 데이터 | 원화 가격(환율 반대 방향 주의), 글로벌 리전 적음 |
| NHN Cloud | https://www.nhncloud.com/kr/pricing | 한국 공공·게임 | 원화 |
| KT Cloud | https://cloud.kt.com/ (요금) | 한국 공공, 회선 | 원화 |

## 저가 VPS

| 공급자 | 가격 출처 | 메모 |
|---|---|---|
| Hetzner | https://www.hetzner.com/cloud | 유럽·미국·싱가포르. 아시아 사용자 지연 확인 필요. 트래픽 포함량이 큼 |
| DigitalOcean | https://www.digitalocean.com/pricing | 싱가포르·방갈로르 등, 단순한 정액 |
| Vultr | https://www.vultr.com/pricing/ | 서울·도쿄 리전 |
| Linode (Akamai) | https://www.linode.com/pricing/ | 도쿄·싱가포르·오사카 등 |

## 지역·규제 체크리스트

- **중국 본토 사용자**: 본토 리전 호스팅에는 ICP 비안이 필요하다(수 주 소요). 비안 없이 홍콩/서울/도쿄에서 서빙하면 지연과 차단 위험이 있다. 본토 + 글로벌이면 멀티 클라우드가 자연스럽다.
- **한국 공공기관·금융**: CSAP(공공), 금융 클라우드 가이드라인 → NCP/NHN/KT 또는 인증받은 해외 공급자 리전만.
- **일본**: 개인정보보호법상 국외 이전 고지, 공공은 ISMAP 등록 서비스.
- **EU 사용자 데이터**: GDPR 데이터 위치·이전 조건.
- **데이터 국내 보관 요구**: 해당 국가 리전이 있는지, 백업·로그까지 국내에 남는지 확인.
- **통화**: 원화·엔화·위안 가격은 USD로 환산해 `catalog`에 넣고, `notes`에 원래 가격과 환율을 적는다.
