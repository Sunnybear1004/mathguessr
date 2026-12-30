import { PageTitle } from '../components/common/ui'
import RegressionPanel from '../components/lab/RegressionPanel'

export default function RegressionLab() {
  return (
    <div>
      <PageTitle
        step="01b · Regression Lab"
        title="오차와 회귀 분석"
        subtitle="(x, y) 쌍을 입력하면 1~3차 함수를 맞추고, 오차·R²·수정 R²·AIC로 후보를 비교합니다. 결과는 근사이며, AI는 엔진이 계산한 오차 값을 해석합니다."
      />
      <RegressionPanel />
    </div>
  )
}
