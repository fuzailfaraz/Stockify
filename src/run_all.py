"""End-to-end runner for Stockify mining modules M1-M9 (after preprocessing)."""

from src.m1_explore import run_m1_explore
from src.m8_kmeans import run_m8_kmeans
from src.m2_rules import run_m2_rules
from src.m3_mis import run_m3_mis
from src.m4_sequences import run_m4_sequences
from src.m5_models import run_m5_models
from src.m6_forecast_anomaly import run_m6_forecast_anomaly
from src.m7_knn import run_m7_knn
from src.m9_report_card import run_m9_report_card
from src.m10_predict import run as run_m10
from src.diversification import compute_252d_correlation_and_vol


def main() -> None:
    print("\n" + "=" * 60 + "\n[M1] EXPLORE\n" + "=" * 60)
    run_m1_explore()
    print("\n" + "=" * 60 + "\n[M8] K-MEANS PERSONALITIES & REGIMES\n" + "=" * 60)
    run_m8_kmeans()
    print("\n" + "=" * 60 + "\n[M2] ASSOCIATION RULES\n" + "=" * 60)
    run_m2_rules()
    print("\n" + "=" * 60 + "\n[M3] MIS RARE CRASH PATTERNS\n" + "=" * 60)
    run_m3_mis()
    print("\n" + "=" * 60 + "\n[M4] SEQUENCES\n" + "=" * 60)
    run_m4_sequences()
    print("\n" + "=" * 60 + "\n[M5] DIRECTION & RISK MODELS\n" + "=" * 60)
    run_m5_models()
    print("\n" + "=" * 60 + "\n[M6] FORECASTING & ANOMALY ALERTS\n" + "=" * 60)
    run_m6_forecast_anomaly()
    print("\n" + "=" * 60 + "\n[M7] KNN HISTORICAL TWIN DAYS\n" + "=" * 60)
    run_m7_knn()
    print("\n" + "=" * 60 + "\n[M9] TRUST SCORE & REPORT CARD\n" + "=" * 60)
    run_m9_report_card()
    run_m10()
    print("\n" + "=" * 60 + "\n[CORR] 252D DIVERSIFICATION MATRIX\n" + "=" * 60)
    compute_252d_correlation_and_vol()


if __name__ == "__main__":
    main()
