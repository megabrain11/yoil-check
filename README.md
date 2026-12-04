# yoil-check

한국어 문서에 적힌 **날짜와 요일이 맞는지** 검사하는 도구입니다.
제안서, 이메일, 공지문, 마크다운 문서에서 틀린 요일과 없는 날짜를 찾아 줍니다.

```text
$ yoil-check 공지.md
공지.md:7:12: error: 2027년 3월 7일은 일요일입니다(적힌 요일: 월)
```

[English](#english) is below.

<!-- 이 README에는 일부러 틀린 날짜 예시가 있어 그 부분은 yoil-check 검사에서 뺍니다. -->
<!-- yoil-check: disable -->
## 왜 필요한가요

`2027년 3월 7일(월)`처럼 날짜 뒤에 요일을 붙이는 글은 많은데, 요일이 틀리는 일도 많습니다.
지난해 문서를 복사해 날짜만 바꾸거나, AI가 초안을 쓰면서 요일을 짐작해 적으면 이런 실수가 생깁니다.
2027년 3월 7일은 일요일이므로 위 문장은 틀렸습니다. 사람이 달력을 보며 하나씩 확인하기는 번거롭습니다.

yoil-check는 문서에서 날짜를 찾아

- 적힌 요일이 실제 요일과 다르면 **오류**로 알려 주고,
- `2월 30일`, `13월 5일`, `2027-02-29`처럼 **없는 날짜**도 오류로 알려 주고,
- 원하면 **공휴일**이나 **이미 지난 날짜**를 경고로 알려 줍니다.
<!-- yoil-check: enable -->

Python 3.9 이상의 표준 라이브러리만 씁니다. 다른 패키지를 설치하지 않아도 됩니다.

## 설치

아직 PyPI에 올리지 않았습니다. 그동안은 git 주소로 설치합니다.

```sh
pip install "git+https://github.com/megabrain11/yoil-check.git"
```

내려받은 폴더에서 바로 설치하거나, 설치 없이 실행할 수도 있습니다.

```sh
pip install .                    # 이 폴더에서 설치
python3 -m yoil_check 문서.md     # 설치 없이 이 폴더에서 실행
```

## 사용 예

예시 문서 [`examples/sample.md`](examples/sample.md)에 일부러 틀린 날짜를 넣어 두었습니다.
아래는 실제 실행 결과입니다(기준일 2026-12-05).

```text
$ yoil-check --today 2026-12-05 examples/sample.md
examples/sample.md:7:12: error: 2027년 3월 7일은 일요일입니다(적힌 요일: 월)
examples/sample.md:8:10: error: 2027년 2월 29일은 없는 날짜입니다(2027년 2월은 28일까지)
examples/sample.md:9:18: error: 2027년 4월 16일은 금요일입니다(적힌 요일: 수) [연도 추정: 8행의 2027년]
examples/sample.md:10:23: error: 2027년 5월 1일은 토요일입니다(적힌 요일: 금) [연도 추정: 8행의 2027년]
yoil-check: 파일 1개 검사, 오류 4건, 경고 0건
```

10행은 작년 문서에서 복사해 요일이 2026년 것으로 남은 경우입니다. 연도는 문서 앞쪽(8행)의 2027년으로 정했습니다.

공휴일 경고도 켜면 이렇게 나옵니다.

```text
$ yoil-check --today 2026-12-05 --holidays examples/sample.md
examples/sample.md:6:12: warning: 2027년 2월 6일은 공휴일입니다(설날 전날) [연도 추정: 1행의 2027년]
examples/sample.md:6:21: warning: 2027년 2월 9일은 공휴일입니다(대체공휴일(설날)) [연도 추정: 1행의 2027년]
examples/sample.md:7:12: error: 2027년 3월 7일은 일요일입니다(적힌 요일: 월)
examples/sample.md:8:10: error: 2027년 2월 29일은 없는 날짜입니다(2027년 2월은 28일까지)
examples/sample.md:9:18: error: 2027년 4월 16일은 금요일입니다(적힌 요일: 수) [연도 추정: 8행의 2027년]
examples/sample.md:10:23: error: 2027년 5월 1일은 토요일입니다(적힌 요일: 금) [연도 추정: 8행의 2027년]
examples/sample.md:10:23: warning: 2027년 5월 1일은 공휴일입니다(노동절) [연도 추정: 8행의 2027년]
yoil-check: 참고: 내장 공휴일 자료가 없는 연도: 2028년 — 이 연도는 공휴일을 검사하지 않았습니다 (내장 자료: 2026, 2027년)
yoil-check: 파일 1개 검사, 오류 4건, 경고 3건
```

<!-- yoil-check: disable -->
같은 예시 문서 안에 있는 다음 내용은 문제로 보지 않습니다.
맞게 쓴 두 자리 연도 `'27. 1. 4.(월)`, 검사 제외 주석이 붙은 줄, 코드 블록 안, 링크 주소 안의 `3월 7일(월)`,
소수 `3.7`, 그리고 `7일(일요일 제외)`입니다.
<!-- yoil-check: enable -->

표준 입력도 읽습니다.

```text
$ echo '3월 7일(일)' | yoil-check --today 2026-12-05 -
<stdin>:1:1: warning: 3월 7일은 2026년이면 토요일, 2027년이면 일요일입니다 — 연도를 적어 주세요 [연도 추정: 기준일 2026-12-05의 연도]
yoil-check: 파일 1개 검사, 오류 0건, 경고 1건
```

<!-- yoil-check: disable -->
## 찾는 날짜 모양

띄어쓰기는 있어도 없어도 됩니다. 괄호는 반각 `()`과 전각 `（）` 모두 됩니다.
요일은 `월`처럼 짧게 써도, `월요일`처럼 길게 써도 됩니다.

| 모양 | 예 |
|---|---|
| 연·월·일 | `2027년 3월 7일(일)`, `2027년 3월 7일 (일요일)`, `2027년 3월 7일 일요일`, `2027년3월7일(일)` |
| 월·일 | `3월 7일(일)`, `12월 7일 월요일` |
| 숫자 | `2027.3.7(일)`, `2027. 3. 7.(일)`, `2027-03-07(일)`, `2027/3/7(일)` |
| 두 자리 연도 | `'27. 3. 7.(일)`, `’27.3.7(일)` (앞에 `'`가 있을 때만. `'69`~`'99`는 1900년대, `'00`~`'68`은 2000년대) |
| 월/일 숫자 | `3/7(일)`, `3.7(일)` (요일이 붙어 있을 때만 날짜로 봅니다) |
| 기간 | `3월 7일(일)~11일(목)`, `3월 7일(일) ~ 3월 11일(목)`, `3/7(일)~3/11(목)`, `3월 7일(일)부터 11일(목)까지` |
| 나열 | `3월 7일(일), 8일(월), 9일(화)`, `3월 7일(일)·8일(월)` |

기간 구분 기호는 `~`, `～`, `〜`, `-`, `–`, `—`, `부터`를 씁니다.
기간이 달이나 해를 넘어가도 됩니다. `3월 30일(화)~2일(금)`의 끝은 4월 2일, `12월 30일(목)~1월 2일(일)`의 끝은 다음 해 1월 2일로 봅니다.
나열(`,` `·` `및`)은 달을 넘기지 않습니다. `1월 31일(일), 30일(토)`의 30일은 1월 30일입니다.

날짜로 보지 **않는** 것:

- 요일이 붙지 않은 숫자: `3.7`, `3/7`, `12.5%`
- 날짜 바로 뒤가 아닌 `(일)`: `작업량(일)`, `5(일) 소요`
- 요일 뒤에 다른 말이 이어지는 괄호: `7일(일요일 제외)`, `3.7(일부)`
- 이름표가 앞에 붙거나 `%`가 뒤에 붙은 월/일 숫자: `그림 2.3(월)`, `표 3.8(화)`, `평점 4.5(토)`, `점유율 3.2(수)%`
  (그림·표·식·절·장·조·항·쪽·평점·점수·평균·점유율·비율·비중·지분율·성장률·증가율·감소율·배율·버전·Fig.·Table·Eq.·Ver.)
- 앞에 `'`가 없는 두 자리 연도: `25. 3. 7.(금)`, `25.3.7(금)` (점과 띄어쓰기가 같은 모양일 때만 두 자리 연도로 보고 건너뜁니다.
  `10. 3/8(화)`, `12. 3.8(화)`처럼 번호 목록 뒤의 날짜는 검사합니다)
- 기간 뒤의 기간·횟수: `4월 28일(수)부터 5일 동안`, `30일간`, `3일째`, `5일씩`, `10일 이내`, `5일 만에`
- 링크 주소 안: `https://example.com/2027-03-07(월)`
- 마크다운 파일(`.md`, `.markdown`)의 코드 블록(```` ``` ````, `~~~`) 안 — `--include-code`로 검사할 수 있습니다
- `13월의 월급`처럼 `일`이 없는 말, 버전 번호 `v1.2`, IP 주소, 전화번호, 시각 `14:30`
- 1900년보다 앞이거나 2099년보다 뒤인 연도

## 검사 항목

| 코드 | 수준 | 내용 | 켜는 방법 |
|---|---|---|---|
| `weekday-mismatch` | 오류 | 적힌 요일이 실제 요일과 다릅니다 | 항상 |
| `invalid-date` | 오류 | 없는 날짜입니다(`2월 30일`, `13월 5일`, `2027-02-29`) | 항상 |
| `ambiguous-year` | 경고 | 기준일의 연도로 정한 날짜의 요일이 그 해와는 다르지만 바로 앞이나 뒤 해와는 맞습니다 | 항상 |
| `holiday` | 경고 | 공휴일입니다 | `--holidays` 또는 `--holiday-file` |
| `past-date` | 경고 | 기준일보다 이전 날짜입니다 | `--past` |

윤년은 그레고리력 규칙을 따릅니다. `2028-02-29`는 있는 날짜이고, `2027-02-29`와 `1900-02-29`는 없는 날짜입니다.
<!-- yoil-check: enable -->

## 연도를 정하는 규칙

<!-- yoil-check: disable -->
`3월 7일(일)`처럼 연도가 없는 날짜는 다음 순서로 연도를 정합니다.

1. 날짜에 적힌 연도 (`2027년 3월 7일`, `2027.3.7`, `'27. 3. 7.`)
2. 같은 문서에서 그 날짜보다 **앞에 있는 가장 가까운 연도**
   (`2027년 상반기 일정` 같은 제목의 `2027년`이나, 앞에 나온 날짜의 연도)
3. `--year` 옵션
4. 기준일(`--today`, 기본은 서울 시간 오늘)의 연도

2~4번으로 정한 연도는 결과 끝에 `[연도 추정: ...]`으로 표시합니다.
예: `[연도 추정: 1행의 2027년]`, `[연도 추정: --year 2027]`, `[연도 추정: 기준일 2026-12-05의 연도]`.
기간의 끝 날짜가 다음 해로 넘어가면 `범위 앞 날짜의 다음 해로 봄`도 함께 표시합니다.
날짜 뒤에 나오는 연도는 쓰지 않습니다. 파일마다 따로 계산합니다.

**4번(기준일)**으로 정한 연도에서 요일이 틀렸는데 바로 다음 해나 앞 해로 보면 요일이 맞을 때는,
연말·연초에 쓰는 문서처럼 해가 바뀌는 경우일 수 있으므로 오류 대신 `ambiguous-year` **경고**를 냅니다.
문서에 적힌 연도(2번)나 `--year`(3번)로 정한 연도는 믿고, 요일이 틀리면 그대로 오류입니다.
예를 들어 기준일이 2026-12-05일 때 `1월 4일(월) 시무식`은
`1월 4일은 2026년이면 일요일, 2027년이면 월요일입니다 — 연도를 적어 주세요`라고 알려 줍니다.
날짜에 연도를 적으면 이 경고는 사라집니다. `--fail-on warning`을 쓰면 이 경고에서도 종료 코드 1이 납니다.
<!-- yoil-check: enable -->

## 옵션

```text
yoil-check [옵션] 경로...
```

| 옵션 | 설명 |
|---|---|
| `경로` | 검사할 파일이나 폴더. 여러 개를 줄 수 있습니다. 표준 입력은 `-` |
| `--year 연도` | 연도 없는 날짜에 쓸 연도(문서 앞쪽에 연도가 없을 때만). 1900~2099 |
| `--today YYYY-MM-DD` | 기준일. 기본은 오늘(서울 시간, UTC+9) |
| `--holidays` | 공휴일인 날짜를 경고합니다(내장 자료가 있는 연도만) |
| `--holiday-file 파일` | 휴일을 더합니다. 여러 번 쓸 수 있고, 쓰면 내장 공휴일 경고(`--holidays`)도 켜집니다 |
| `--past` | 기준일보다 이전 날짜를 경고합니다 |
| `--format text\|json` | 출력 형식. 기본 `text` |
| `-q`, `--quiet` | 아무것도 출력하지 않고 종료 코드로만 알립니다(파일 오류는 표시) |
| `--fail-on error\|warning\|never` | 종료 코드 1을 낼 기준. 기본 `error` |
| `--ext .md,.txt` | 폴더 안에서 찾을 확장자(쉼표로 구분). 기본 `.md,.txt` |
| `--exclude 패턴` | 건너뛸 파일·폴더. 폴더 기준 상대 경로나 이름에 맞춰 봅니다(예: `examples`, `'*.txt'`, `'docs/old/*'`). 직접 준 경로에도 적용됩니다(준 경로 그대로나 마지막 이름). 여러 번 쓸 수 있습니다 |
| `--markdown` | 모든 입력(표준 입력 포함)을 마크다운으로 보고 코드 블록을 건너뜁니다 |
| `--include-code` | 마크다운 코드 블록 안도 검사합니다 |
| `--version` | 버전을 보여 줍니다 |

폴더를 주면 안쪽 폴더까지 찾습니다. 이름이 `.`으로 시작하는 폴더, `node_modules`, `__pycache__`는 건너뜁니다.
파일을 직접 주면 확장자와 상관없이 검사합니다. 같은 파일을 여러 번 주어도 한 번만 검사합니다.

코드 블록(```` ``` ````, `~~~`)은 `.md`·`.markdown` 파일에서만 건너뜁니다. `.txt` 파일이나 표준 입력에서는
`~~~~~` 같은 장식 줄을 코드 블록으로 보지 않고 모두 검사합니다. 마크다운으로 보게 하려면 `--markdown`을 쓰세요.

### 휴일 파일 형식

한 줄에 날짜 하나를 씁니다. 이름은 써도 되고 안 써도 됩니다. `#`으로 시작하는 줄은 주석입니다.

```text
# 회사 휴일 (예시)
2027-12-31 회사 휴무일
2028-01-03 창립기념일
2028-01-04
```

`--holiday-file`을 쓰면 내장 공휴일과 파일의 휴일을 함께 봅니다. 내장 자료가 없는 연도의 날짜가 있으면
"내장 공휴일 자료가 없는 연도" 안내가 나옵니다. 그 연도는 휴일 파일에 적은 날짜만 검사한 것입니다.

### 출력과 종료 코드

기본 출력은 한 줄에 문제 하나입니다. 열 번호는 1부터 세는 글자 위치입니다.

```text
경로:줄:열: error: 메시지
경로:줄:열: warning: 메시지
```

문제 목록은 표준 출력으로, 요약과 참고 안내는 표준 오류로 나갑니다.
출력을 `head`처럼 일찍 닫는 프로그램으로 넘겨도 오류 없이 끝납니다.

`--format json`은 다음과 같은 모양입니다(실제 출력).

```json
{
  "version": "0.1.0",
  "today": "2026-12-05",
  "findings": [
    {
      "path": "<stdin>",
      "line": 1,
      "column": 6,
      "end_column": 20,
      "severity": "error",
      "code": "weekday-mismatch",
      "message": "2027년 3월 7일은 일요일입니다(적힌 요일: 월)",
      "text": "2027년 3월 7일(월)",
      "year": 2027,
      "month": 3,
      "day": 7,
      "year_inferred": false,
      "year_source": "written",
      "weekday_written": "월",
      "weekday_actual": "일",
      "date": "2027-03-07"
    }
  ],
  "summary": {"files": 1, "errors": 1, "warnings": 0},
  "notes": [],
  "input_errors": []
}
```

`end_column`은 날짜 바로 다음 글자의 열입니다. `year_source`는 `written`(적힌 연도), `document`(문서 앞쪽 연도),
`option`(`--year`), `today`(기준일), `range`(적힌 연도의 기간 앞 날짜에서 해를 넘김) 가운데 하나입니다.
없는 날짜는 `date`가 `null`입니다. `ambiguous-year`의 `year`는 추정한 해입니다.

| 종료 코드 | 뜻 |
|---|---|
| 0 | 문제 없음(또는 `--fail-on` 기준보다 낮은 문제만 있음) |
| 1 | `--fail-on` 기준 이상의 문제가 있음 |
| 2 | 사용법 오류, 없는 파일, 읽을 수 없는 파일 |

### 문자 인코딩

UTF-8과 BOM이 붙은 UTF-8을 읽습니다. UTF-8로 읽을 수 없으면 CP949(EUC-KR)로 다시 읽고 그렇게 했다고 알려 줍니다.
둘 다 안 되면 그 파일은 오류(종료 코드 2)로 알리고 다른 파일은 계속 검사합니다. UTF-16 파일은 읽지 않습니다.

## 검사에서 빼기

<!-- yoil-check: disable -->
같은 줄에 주석을 달면 그 줄은 검사 결과에서 뺍니다. 주석 모양은 상관없습니다.

```markdown
- 예전 공지 인용: 3월 7일(월) <!-- yoil-check: disable-line -->
<!-- yoil-check: disable-next-line -->
- 이 줄도 빠집니다: 3월 7일(월)
```

```text
보고일 2027.3.7(월)  # yoil-check: disable-line
```

여러 줄은 아래처럼 `disable` 주석과 `enable` 주석 사이에 두면 뺍니다. 이 주석은 한 줄의 끝에 따로 있어야 합니다
(`<!-- ... -->`, `# ...`, `// ...` 모양). 이 구간은 코드 블록처럼 아예 읽지 않으므로, 안에 적힌 연도도
연도 추정에 쓰지 않습니다. `enable` 주석이 없으면 파일 끝까지 뺍니다.

```markdown
<!-- yoil-check: disable -->
| 틀린 예 | 2027년 3월 7일(월) |
<!-- yoil-check: enable -->
```
<!-- yoil-check: enable -->

파일이나 폴더 전체를 빼려면 `--exclude`를 씁니다. 이 저장소도 일부러 틀린 날짜를 넣은 `examples` 폴더를 빼고
`yoil-check --exclude examples .`로 스스로를 검사하며, CI에서 이 검사가 깨끗해야 통과합니다.

마크다운 코드 블록 안은 기본으로 검사하지 않습니다. 인라인 코드(`` `...` ``)는 검사합니다.

## 공휴일 자료

내장 공휴일 자료는 **2026년과 2027년**만 있습니다. 둘 다 공식 자료를 직접 열어 확인했습니다(2026-12-05).
다른 연도는 공식 자료로 확인하지 않았으므로 넣지 않았습니다. 그런 연도의 날짜가 있으면 참고 안내를 보여 줍니다.

- 일요일을 뺀 관공서의 공휴일입니다. 국경일, 1월 1일, 설·추석 연휴, 부처님 오신 날, 노동절, 어린이날,
  현충일, 기독탄신일, 선거일(2026-06-03 전국동시지방선거), 대체공휴일이 들어 있습니다.
- 2026년 4월 개정으로 **노동절(5월 1일)과 제헌절(7월 17일)이 2026년부터 공휴일**입니다.
  개정 규정은 2026-05-01부터 시행되었고(노동절), 제헌절 부분은 2026-05-11부터 시행되었습니다. 두 날에도 대체공휴일이 적용됩니다.
- 지방공휴일과 임시공휴일은 들어 있지 않습니다. 2026-12-05까지 2026·2027년 임시공휴일 지정 자료는 찾지 못했습니다.
  필요하면 `--holiday-file`로 더하세요.

공식 출처:

1. 관공서의 공휴일에 관한 규정 [시행 2026. 5. 11.] [대통령령 제36290호, 2026. 4. 30., 일부개정] — 국가법령정보센터
   <https://www.law.go.kr/법령/관공서의공휴일에관한규정> (제2조 공휴일, 제3조 대체공휴일)
2. 우주항공청 「2027년 월력요항」 발표 (2026-06-29, 관보 게재) — 정책브리핑
   <https://www.korea.kr/briefing/pressReleaseView.do?newsId=156768474>
3. 우주항공청 「2026년 월력요항」 발표 (2025-06-30, 관보 게재) — 정책브리핑
   <https://www.korea.kr/briefing/pressReleaseView.do?newsId=156738544>
4. 인사혁신처 「올해부터 노동절, 제헌절 공휴일로」 (2026-04-28 국무회의 의결)
   <https://www.mpm.go.kr/mpm/comm/newsPress/newsPressRelease/?cntId=4250&mode=view>

2026년 자료는 2026년 월력요항(2025-06-30)에 규정 개정으로 생긴 노동절(5-01)과 제헌절(7-17)을 더한 것입니다.
자세한 내용과 확인 방법은 [`yoil_check/data/README`](yoil_check/data/README)에 있습니다.
테스트는 규정 제3조의 대체공휴일 규칙을 다시 계산해 내장 자료와 같은지 확인합니다.

## pre-commit에서 쓰기

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/megabrain11/yoil-check
    rev: v0.1.0
    hooks:
      - id: yoil-check
        # args: [--holidays]
```

`.md`, `.markdown`, `.txt` 파일을 검사합니다.

## GitHub Actions에서 쓰기

```yaml
- uses: actions/checkout@v5
- uses: megabrain11/yoil-check@v0.1.0
  with:
    paths: |          # 한 줄에 경로 하나(공백이 든 경로도 됩니다). 기본 "."
      docs
      회의 자료/공지.md
    args: --holidays --exclude examples   # 추가 옵션(선택)
```

이 액션은 자체 Python을 따로 준비해 쓰므로, 작업의 다른 단계가 쓰는 Python 설정을 바꾸지 않습니다.

## 라이브러리로 쓰기

```python
import datetime
from yoil_check import check_text

findings = check_text("2027년 3월 7일(월) 회의", today=datetime.date(2026, 12, 5))
for f in findings:
    print(f.line, f.column, f.severity, f.code, f.message)
# 1 1 error weekday-mismatch 2027년 3월 7일은 일요일입니다(적힌 요일: 월)
```

`check_text(text, *, path="<text>", year=None, today=None, holidays=False, extra_holidays=None, past=False, include_code=False, markdown=True)`는
`Finding` 목록을 돌려줍니다. `Finding`에는 `path`, `line`, `column`, `end_column`, `severity`, `code`, `message`, `text`,
`year`, `month`, `day`, `year_inferred`, `year_source`, `weekday_written`, `weekday_actual`이 있고,
`date`, `format()`, `to_dict()`를 쓸 수 있습니다.

- `extra_holidays`에는 `{datetime.date: "이름"}`을 넘깁니다. 명령줄의 `--holiday-file`처럼 내장 공휴일도 함께 켭니다.
- `markdown=True`(기본)이면 코드 블록을 건너뜁니다. 일반 텍스트라면 `markdown=False`를 주세요.
  명령줄은 `.md`·`.markdown` 파일과 `--markdown`을 준 경우에만 마크다운으로 봅니다.

## 한계

<!-- yoil-check: disable -->
- 연도 없는 날짜의 연도는 짐작입니다. `2025년 대비 20% 증가` 같은 문장의 연도도 "앞에 적힌 연도"로 씁니다.
  결과의 `[연도 추정: ...]`을 확인하세요. 필요하면 날짜에 연도를 쓰거나 `--year`를 주세요.
- 기준일 연도로 짐작한 날짜는 요일이 틀려도 앞뒤 해와 맞으면 경고(`ambiguous-year`)만 냅니다. 이때 진짜 실수도 경고로만 보일 수 있습니다.
- `3.7(일)` 같은 월/일 숫자는 이름표나 `%`가 없으면 날짜로 봅니다. 그래서 `소요 3.5(일)`처럼 "3.5일"을 뜻하는 소수는
  3월 5일로 읽습니다. 이름표 목록에 없는 말(`점수표 3.2(수)` 등)도 마찬가지입니다. 이런 줄은 검사 제외 주석을 다세요.
- `'`가 없는 두 자리 연도(`25. 3. 7.(금)`)는 검사하지 않습니다. 한자 요일(`(月)`), 영어 요일(`Mon`), 음력 날짜도 읽지 않습니다.
- 월이 빠진 날짜(`7일(일)`)는 기간이나 나열의 뒤쪽에 올 때만 읽습니다. `3월 7~11일(목)`처럼 앞쪽에만 월이 있는 모양은 읽지 않습니다.
- 한 날짜가 두 줄에 걸쳐 있으면 찾지 못합니다. 들여쓰기(4칸) 코드 블록과 HTML 주석 안은 검사합니다.
- 공휴일 자료는 2026·2027년만 있습니다. 임시공휴일·지방공휴일은 없습니다.
- 1900~2099년만 검사합니다. 1896년 이전 한국은 양력을 쓰지 않았고, 날짜 계산은 그레고리력 기준입니다.
- 열 번호는 글자 수 기준이라, 화면에서 한글이 두 칸을 차지하는 편집기와는 다르게 보일 수 있습니다.
<!-- yoil-check: enable -->

## 기여

[`CONTRIBUTING.md`](CONTRIBUTING.md)를 보세요. 테스트는 `python3 -m unittest discover -s tests -t .`로 돌립니다.

## 라이선스

MIT. [`LICENSE`](LICENSE)를 보세요.

---

<!-- yoil-check: disable -->
## English

**yoil-check** is a small linter that catches **wrong weekdays and impossible dates in Korean text**
(proposals, emails, notices, Markdown). *Yoil* (요일) means "day of the week".
For example, `2027년 3월 7일(월)` ("Mon, March 7, 2027") is wrong because 2027-03-07 is a Sunday.

- Pure Python standard library, Python 3.9+. Console script `yoil-check`, also `python3 -m yoil_check`.
- Not on PyPI yet: `pip install "git+https://github.com/megabrain11/yoil-check.git"`.

```text
$ yoil-check --today 2026-12-05 examples/sample.md
examples/sample.md:7:12: error: 2027년 3월 7일은 일요일입니다(적힌 요일: 월)
examples/sample.md:8:10: error: 2027년 2월 29일은 없는 날짜입니다(2027년 2월은 28일까지)
...
```

**Recognized forms**: `2027년 3월 7일(일)`, `3월 7일 일요일`, `2027.3.7(일)`, `2027. 3. 7.(일)`, `2027-03-07(일)`,
`2027/3/7(일)`, `'27. 3. 7.(일)` (two-digit year only after an apostrophe), `3/7(일)`, `3.7(일)`, ranges such as
`3월 7일(일)~11일(목)` and `3/7(일)~3/11(목)` (also across month/year ends), and lists such as `3월 7일(일), 8일(월)`
(lists never roll over to the next month). Half- and full-width parentheses, short (`월`) or long (`월요일`) weekdays.
Ignored: plain decimals, `(일)` not attached to a date, `7일(일요일 제외)`, month/day numbers after a label
(`그림 2.3(월)`, `표 3.8(화)`, `평점 4.5(토)`, `Fig.`, `Table`) or before `%`, bare two-digit years with matching dots
and spacing (`25. 3. 7.`, `25.3.7`; dates after list numbers such as `10. 3/8(화)` are still checked),
durations after a range word (`부터 5일 동안`), URLs, and fenced code blocks in Markdown files.

**Checks**: `weekday-mismatch` (error), `invalid-date` (error), `ambiguous-year` (warning: the year came only from the
reference date and the weekday fits the next or previous year instead, e.g. `1월 4일(월)` checked in December 2026;
years from the document or `--year` stay errors), `holiday` (warning,
`--holidays` / `--holiday-file`), `past-date` (warning, `--past`).

**Year inference** for dates without a year: the year written on the date > the nearest preceding explicit year in the
same document > `--year` > the year of `--today` (default: today in Asia/Seoul). Inferred years are marked
`[연도 추정: ...]` in messages and `year_inferred` / `year_source` in JSON.

**Options**: `--year`, `--today`, `--holidays`, `--holiday-file FILE` (one `YYYY-MM-DD [name]` per line; also turns on
the bundled holidays), `--past`, `--format text|json`, `-q/--quiet` (no output, exit code only),
`--fail-on error|warning|never`, `--ext .md,.txt` (for directories), `--exclude GLOB` (also applies to paths given
directly), `--markdown` (treat every input,
including stdin, as Markdown), `--include-code`, `--version`. Paths may be files, directories or `-` (stdin); duplicates
are checked once. Fenced code blocks are skipped only in `.md`/`.markdown` files (or with `--markdown`).
Exit codes: 0 clean, 1 findings at or above `--fail-on`, 2 usage or I/O error.
Suppression: `yoil-check: disable-line`, `yoil-check: disable-next-line`, or a `yoil-check: disable` …
`yoil-check: enable` region, in any comment style. Files are read as UTF-8 (BOM allowed) with a reported CP949/EUC-KR
fallback. This repository checks itself with `yoil-check --exclude examples .` in CI.

**Holiday data**: bundled only for **2026 and 2027**, verified on 2026-12-05 against official sources: the
Regulation on Holidays of Government Offices (관공서의 공휴일에 관한 규정, Presidential Decree No. 36290 of 2026-04-30)
on law.go.kr, and the Korea AeroSpace Administration's official calendar data (월력요항) for 2026 and 2027 on korea.kr.
The amended decree took effect on 2026-05-01, making Labor Day (May 1) a public holiday; its change that makes
Constitution Day (July 17) a public holiday took effect on 2026-05-11. Local and temporary holidays are not included.
See the Korean section above and `yoil_check/data/README` for URLs.

**Integrations**: `.pre-commit-hooks.yaml` (hook id `yoil-check`) and a composite GitHub Action (`action.yml`, inputs
`paths` (newline-separated, spaces allowed), `args`, `python-version`; it does not change the job's Python).

**Library**: `from yoil_check import check_text` → `list[Finding]`. `extra_holidays` also enables the bundled holidays,
like `--holiday-file`; `markdown=True` (default) skips fenced code blocks.

**Limitations**: year inference is a heuristic; `3.5(일)` meaning "3.5 days" is still read as March 5 unless a listed
label or `%` marks it as a number; Hanja/English weekdays and lunar dates are not supported; years 1900–2099 only.
<!-- yoil-check: enable -->

License: MIT.
