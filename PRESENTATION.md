---
marp: true
theme: default
paginate: true
size: 16:9
math: katex
style: |
  section { font-family: "Malgun Gothic", "Noto Sans CJK KR", sans-serif; font-size: 29px; color: #183440; padding: 44px 64px; }
  h1, h2, strong { color: #00675f; }
  table { font-size: 0.82em; }
  small { font-size: 0.65em; }
---

# 전력과 날씨로 에너지 이상일 찾기

**전력값이 정상일 평균에 가까운 날도 탐지할 수 있을까?**

2022년 6월 21일의 전력값은 **209.68**이었다.  
2021년 정상일의 전력 평균은 **206.43**이었지만, 이날의 실제 레이블은 **이상**이었다.

| 담당 | 맡은 작업 |
|---|---|
| 장재민 | 학습·예측 함수 구현, 확률 계산 설명, 최종 실행 확인 |
| 윤동규 | 특징 조합 설계, 월별 검증, 임계값별 성능과 오탐·미탐 분석 |

[프로젝트 README](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/README.md) · [6월 21일 관측값이 담긴 testing.csv](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/testing.csv)

---

## 전력과 날씨 중 어떤 정보가 이상일을 구분할까?

| 첫 실험의 입력 | 비교 목적 |
|---|---|
| 전력만 | 전력값 하나로 찾아낼 수 있는 이상일 확인 |
| 평균 기온·평균 습도 | 날씨만으로 얻는 탐지 성능 측정 |
| 평균 기온·평균 습도 + 전력 | 같은 날씨 입력에 전력을 더한 효과 비교 |
| 전체 7개 | 최고·최저 기온과 습도까지 포함한 효과 비교 |

추가 실험에서는 기온만, 습도만, 기온+전력 등으로 나눠 **총 9개 조합**을 비교했다. 기온과 습도는 각각 평균·최고·최저 세 값으로 구성된다.

[README · 특징 선택 근거](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/README.md#특징-선택과-임계값-실험) · [bayes.py · 특징 조합 정의](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/bayes.py#L9)

---

## 하루의 관측값으로 두 클래스의 점수를 구한다

| 단계 | 코드에 들어가는 값 | 코드에서 얻는 값 |
|---|---|---|
| 학습 | 2021년 365일의 전력·날씨와 정답 | 정상·이상의 비율과 클래스별 특징 분포 |
| 예측 | 2022년 하루의 관측값과 학습된 분포 | 정상(0) 또는 이상(1) |
| 평가 | 날짜별 예측과 실제 정답 | 정확도·정밀도·재현율·F1 |

입력은 **전력, 평균·최고·최저 기온, 평균·최고·최저 습도**로 최대 7개다. 두 모델 모두 이상일의 사전확률을 $40/365$로 학습한다.

[README · 코드 따라 읽기](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/README.md#코드-따라-읽기) · [training.csv](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/training.csv) · [bayes.py · 학습과 예측](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/bayes.py#L36)

---

## 같은 값을 두 분포는 다르게 평가한다

| | 가우시안 | 균등분포 |
|---|---|---|
| 특징별 학습값 | 평균과 분산 | 최솟값과 최댓값 |
| 새 관측값의 밀도 | 평균에서 멀어질수록 감소 | 학습 구간 안에서는 일정, 밖에서는 0 |

균등분포에서 두 클래스의 우도가 모두 0이면 사전확률로 판정한다.

두 모델은 클래스 안에서 특징이 독립이라고 가정한다. 클래스 점수는 **로그 사전확률 + 각 특징의 로그밀도 합**이다.

가우시안에서 6월 21일의 **이상 점수 − 정상 점수**는 전력만 쓰면 **−3.10**, 날씨까지 쓰면 **+5.76**이다. 임계값 0.8의 경계 $\ln(0.8/0.2)=1.386$을 넘어 전체 모델은 이상으로 판정했다.

[README · 모델과 확률 계산](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/README.md#모델과-확률-계산) · [bayes.py · 두 분포의 판정식](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/bayes.py#L59)

---

## 첫 실험에서는 40개 설정을 비교했다

![bg right:45% contain](results/thresholds.png)

전력만, 평균 날씨만, 두 입력의 결합, 전체 7개 특징을 비교했다. 각 조합에 임계값 10개를 적용했다.

**2021년 월별 검증**  
1월부터 6월까지의 데이터로 학습해 7월을 예측했다. 8월을 예측할 때는 7월 데이터까지 학습에 포함했다. 같은 방식으로 12월까지 예측한 184일의 결과를 모아 F1을 계산했다.

**전체 7개 · 임계값 0.8**  
검증 F1 **53.97%** → 2022년 테스트 F1 **79.59%**

[README · 특징 선택](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/README.md#특징-선택과-임계값-실험) · [experiment.py](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/experiment.py)  
[검증 40행](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/results/validation.csv) · [최종 테스트 1행](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/results/test.csv)

---

## 임계값을 고정하면 분포와 특징의 효과를 비교할 수 있다

**2022년 테스트 F1 · 모든 조합의 임계값 0.8**

| 입력 조합 | 가우시안 | 균등분포 |
|---|---:|---:|
| 기온 3개 | 77.48% | 86.27% |
| 기온 3개 + 습도 3개 | 80.81% | 71.26% |
| 기온 3개 + 전력 | 78.50% | **92.63%** |
| 전체 7개 | 79.59% | 76.54% |

기온+전력에서는 균등분포가 실제 이상 **47일 중 44일**을 찾고 **4일**에 오탐을 냈다. 기온+습도에서는 가우시안의 F1이 더 높았다.

[README · 가우시안·균등분포 비교](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/README.md#가우시안균등분포-비교) · [compare_distributions.py](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/compare_distributions.py) · [18개 결과 전체](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/results/distribution_comparison.csv)

---

## 2022년에는 균등분포·기온+전력이 더 많은 이상일을 찾았다

**2021년 검증에서 고른 설정으로 2022년 365일을 예측한 결과**

| 설정 | 정확도 | 정밀도 | 재현율 | F1 |
|---|---:|---:|---:|---:|
| 가우시안 · 기온+습도 · 0.9 | 93.97% | 77.78% | 74.47% | 76.09% |
| 균등분포 · 기온+전력 · 0.05 | 97.26% | 86.27% | 93.62% | 89.80% |

실제 이상 47일 중 탐지는 **35일 → 44일**, 정상 318일에서 오탐은 **10일 → 7일**이었다. 두 설정은 분포·특징·임계값이 함께 달라 이 차이는 설정 전체의 결과로 해석한다.

균등분포·기온+전력 설정 재현 명령

```bash
python bayes.py -t training.csv -u testing.csv --features temperature_power --distribution uniform --threshold 0.05
```

[테스트 180행](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/results/threshold_study/test.csv) · [네 지표의 그래프와 표](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/results/threshold_study/README.md) · [평가 지표 계산 코드](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/bayes.py#L80)

---

## 다음 실험에서도 코드가 설정을 자동으로 고른다

**분포 2개 × 특징 조합 9개 × 임계값 10개**  
2021년 검증 F1을 먼저 비교하고, 동률이면 정밀도를 비교한다.

```python
best = max(validation, key=lambda r: (r["f1"], r["precision"]))
```

| 분포별 검증 선택 | 임계값 | 2021년 검증 F1 | 2022년 테스트 F1 |
|---|---:|---:|---:|
| 가우시안 · 기온+습도 | 0.9 | **59.02%** | 76.09% |
| 균등분포 · 기온+전력 | 0.05 | 55.17% | **89.80%** |

전체 후보 중 **검증** 1위는 가우시안이었다. 두 분포의 대표 설정을 다음 해에 적용했을 때는 균등분포가 더 높은 F1을 기록했다.

[README · 분포별 임계값 실험](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/README.md#분포별-임계값-실험) · [threshold_study.py · 선택 코드](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/threshold_study.py#L73) · [검증 180행](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/results/threshold_study/validation.csv)

---

## 부록 · README에서 실행 파일과 결과 찾기

| README 항목 | 실행·구현 파일 | 확인할 데이터 또는 결과 |
|---|---|---|
| 실행 / 코드 따라 읽기 | [bayes.py](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/bayes.py) | [학습](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/training.csv) · [테스트](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/testing.csv) |
| 특징 선택과 임계값 실험 / 최종 테스트 | [experiment.py](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/experiment.py) | [검증 표](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/results/validation.csv) · [임계값 그래프](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/results/thresholds.png) · [테스트 표](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/results/test.csv) |
| 가우시안·균등분포 비교 | [compare_distributions.py](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/compare_distributions.py) | [임계값 0.8 비교표](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/results/distribution_comparison.csv) |
| 분포별 임계값 실험 | [threshold_study.py](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/threshold_study.py) | [검증·테스트 전체 표와 그래프](https://github.com/wodoa44-dot/commath/blob/463f3ff4afb4b06797813d4b37b68fb2a749c410/results/threshold_study/README.md) |

저장소 루트에서 전체 분포·임계값 비교를 재현하는 명령

```bash
python -m pip install -r requirements.txt
python threshold_study.py
```
