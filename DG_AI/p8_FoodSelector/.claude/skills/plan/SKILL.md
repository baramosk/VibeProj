---
name: plan
description: "/plan [기능설명] — plan 에이전트를 호출해 기능의 요구사항 분석, 데이터(JSON) 스펙, API 스펙을 docs/에 설계한다."
argument-hint: "[기능설명]"
disable-model-invocation: true
context: fork
agent: plan
---

다음 기능을 FoodSelector 프로젝트에 맞게 논리적으로 설계하라.

## 설계 대상 기능
$ARGUMENTS

(위 내용이 비어 있으면 설계를 시작하지 말고, "설계할 기능을 `/plan [기능설명]` 형식으로 입력해 주세요."라고만 답하라.)

## 진행 순서
1. **현황 파악**: `docs/`의 기존 문서(requirements.md, data-spec.md, api-spec.md)와 `CLAUDE.md`, 관련 코드(`app/`, `static/` 등)가 있으면 먼저 읽는다. 기존 스펙과 충돌하는 부분을 찾는다.
2. **요구사항 분석** → `docs/requirements.md`에 이 기능 섹션 추가/갱신
   - 기능 요구사항 / 비기능 요구사항
   - 사용자 시나리오(단계별 흐름, 예외 흐름 포함)
   - MVP 범위와 이후 단계 구분
   - 모호한 점은 "확인 필요" 목록으로 분리 (추측으로 채우지 않음)
3. **데이터(JSON) 스펙** → `docs/data-spec.md`
   - 엔티티별 필드 표: 이름(snake_case) / 타입 / 필수 / 허용 값 / 예시 / 설명
   - 실제 JSON 예시 포함, 저장 데이터와 API 요청·응답 스키마 구분
4. **API 스펙** → `docs/api-spec.md`
   - 메서드, 경로, 파라미터/바디, 응답, 에러 응답(프로젝트 공통 형식)
   - Pydantic 모델로 바로 옮길 수 있을 만큼 구체적으로
5. 각 문서 하단 "변경 이력"에 한 줄 기록.

## 최종 보고 (한국어)
- 작성·수정한 문서 목록
- 설계 요약 (핵심 엔티티, 엔드포인트)
- **확인 필요** 질문 목록
- **dev 에이전트 작업 체크리스트** / **design 에이전트 작업 체크리스트**
