# 기여 안내

고마워요! 작은 고침도 환영합니다.

## 개발 환경

외부 패키지가 필요 없습니다. Python 3.9 이상이면 됩니다.

```sh
python3 -m unittest discover -s tests -t .      # 전체 테스트
python3 -m yoil_check examples/sample.md         # 설치 없이 실행
python3 -m yoil_check --exclude examples .       # 저장소 자기 검사(문제 없음이어야 함)
```

일부러 틀린 날짜 예시를 문서에 쓸 때는 줄 끝 주석 `<!-- yoil-check: disable -->`과
`<!-- yoil-check: enable -->` 사이에 두세요. 버그를 고칠 때는 실패하는 테스트를 먼저 더해 주세요.

## 원칙

- 표준 라이브러리만 씁니다. Python 3.9에서도 돌아가야 합니다.
- 새 날짜 모양을 더하면 맞는 경우, 틀린 경우, 날짜가 아닌데 비슷한 경우(오탐) 테스트를 함께 더합니다.
- 오탐(문제가 아닌데 문제라고 하는 것)을 줄이는 쪽을 먼저 생각합니다. 애매하면 날짜로 보지 않습니다.
- 메시지는 쉬운 한국어로 씁니다.
- 예시에는 실제 사람, 회사, 고객 이름을 쓰지 않습니다.

## 공휴일 자료

`yoil_check/data/holidays_kr.tsv`에는 **공식 자료로 직접 확인한 연도만** 넣습니다.
새 연도를 넣을 때는 우주항공청이 관보에 낸 그해 월력요항과 국가법령정보센터의
「관공서의 공휴일에 관한 규정」 최신 본문을 확인하고, 출처 URL과 확인 날짜를
`yoil_check/data/README`와 `README.md`에 적어 주세요. `tests/test_holidays.py`의
대체공휴일 규칙 테스트도 함께 고칩니다.

## 변경 기록

눈에 띄는 변경은 `CHANGELOG.md`에 적어 주세요.
