"""Bloomly sulama veri seti için keşifsel veri analizi ve grafikler."""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

try:
    from .preprocessing import (
        DEFAULT_DATASET_PATH,
        SENSOR_COLUMNS,
        add_irrigation_start_target,
        add_lagged_features,
        load_dataset,
    )
except ImportError:
    from preprocessing import (  # type: ignore[no-redef]
        DEFAULT_DATASET_PATH,
        SENSOR_COLUMNS,
        add_irrigation_start_target,
        add_lagged_features,
        load_dataset,
    )


CORRELATION_COLUMNS = [*SENSOR_COLUMNS, "Pump_Status"]


def print_dataset_overview(dataframe: pd.DataFrame) -> None:
    """Temel veri seti bilgilerini, eksikleri ve istatistikleri yazdırır."""
    print("\n--- İLK 5 SATIR ---")
    print(dataframe.head())

    print("\n--- VERİ SETİ BOYUTU ---")
    print(dataframe.shape)

    print("\n--- SÜTUN İSİMLERİ ---")
    print(dataframe.columns.tolist())

    print("\n--- VERİ TİPLERİ ---")
    print(dataframe.dtypes)

    print("\n--- VERİ SETİ BİLGİLERİ ---")
    dataframe.info()

    print("\n--- EKSİK VERİLER ---")
    print(dataframe.isnull().sum())

    print("\n--- TEKRAR EDEN KAYITLAR ---")
    print(dataframe.duplicated().sum())

    print("\n--- İSTATİSTİKSEL ÖZET ---")
    print(dataframe.describe().to_string())


def analyze_pump_distribution(dataframe: pd.DataFrame) -> None:
    """Pompa sınıf dağılımını yazdırır ve çubuk grafik oluşturur."""
    print("\n--- POMPA DURUMU DAĞILIMI ---")
    print(dataframe["Pump_Status"].value_counts())

    print("\n--- POMPA DURUMU YÜZDELERİ ---")
    print(dataframe["Pump_Status"].value_counts(normalize=True) * 100)

    plt.figure(figsize=(8, 5))
    sns.countplot(data=dataframe, x="Pump_Status")
    plt.title("Pump Status Distribution")
    plt.xlabel("Pump Status")
    plt.ylabel("Number of Records")
    plt.tight_layout()


def analyze_correlations(dataframe: pd.DataFrame) -> pd.DataFrame:
    """Sensör-pompa korelasyonlarını yazdırır ve ısı haritası oluşturur."""
    correlation_matrix = dataframe[CORRELATION_COLUMNS].corr()

    print("\n--- KORELASYON MATRİSİ ---")
    print(correlation_matrix.to_string())

    plt.figure(figsize=(10, 7))
    sns.heatmap(
        correlation_matrix,
        annot=True,
        cmap="coolwarm",
        fmt=".2f",
        vmin=-1,
        vmax=1,
    )
    plt.title("Bloomly - Correlation Matrix")
    plt.tight_layout()

    return correlation_matrix


def analyze_sensor_values_by_pump(dataframe: pd.DataFrame) -> None:
    """Pompa durumlarına göre sensör ortalamalarını ve toprak nemini inceler."""
    print("\n--- POMPA DURUMUNA GÖRE SENSÖR ORTALAMALARI ---")
    print(dataframe.groupby("Pump_Status")[SENSOR_COLUMNS].mean())

    plt.figure(figsize=(8, 5))
    sns.boxplot(
        data=dataframe,
        x="Pump_Status",
        y="Soil_Moisture_pct",
    )
    plt.title("Soil Moisture by Pump Status")
    plt.xlabel("Pump Status")
    plt.ylabel("Soil Moisture (%)")
    plt.tight_layout()


def plot_time_series(dataframe: pd.DataFrame) -> None:
    """Toprak nemini ve pompanın açık olduğu zamanları kronolojik gösterir."""
    plt.figure(figsize=(14, 6))
    plt.plot(
        dataframe["Timestamp"],
        dataframe["Soil_Moisture_pct"],
        label="Soil Moisture",
        color="green",
    )

    pump_on = dataframe[dataframe["Pump_Status"] == 1]
    plt.scatter(
        pump_on["Timestamp"],
        pump_on["Soil_Moisture_pct"],
        color="red",
        label="Pump On",
        zorder=3,
    )

    plt.title("Bloomly - Soil Moisture and Irrigation Events")
    plt.xlabel("Date")
    plt.ylabel("Soil Moisture (%)")
    plt.legend()
    plt.xticks(rotation=45)
    plt.tight_layout()


def analyze_irrigation_starts(dataframe: pd.DataFrame) -> pd.DataFrame:
    """Pompanın kapalıdan açığa geçtiği sulama başlangıçlarını inceler."""
    analyzed_dataframe = add_lagged_features(dataframe)
    analyzed_dataframe = add_irrigation_start_target(analyzed_dataframe)
    irrigation_starts = analyzed_dataframe[
        analyzed_dataframe["Irrigation_Start"] == 1
    ]

    print("\n--- SULAMA BAŞLANGIÇLARI ---")
    print(
        irrigation_starts[
            [
                "Timestamp",
                "Previous_Soil_Moisture_pct",
                "Soil_Moisture_pct",
                "Pump_Status",
            ]
        ].to_string(index=False)
    )

    print("\nToplam sulama başlangıcı:")
    print(len(irrigation_starts))

    return irrigation_starts


def run_analysis(
    file_path: Path | str = DEFAULT_DATASET_PATH,
    show_plots: bool = True,
) -> pd.DataFrame:
    """Bütün keşifsel analizleri çalıştırır ve sıralanmış veriyi döndürür."""
    dataframe = load_dataset(file_path)

    print_dataset_overview(dataframe)
    analyze_pump_distribution(dataframe)
    analyze_correlations(dataframe)
    analyze_sensor_values_by_pump(dataframe)
    plot_time_series(dataframe)
    analyze_irrigation_starts(dataframe)

    if show_plots:
        plt.show()

    return dataframe


def main() -> None:
    """Komut satırından keşifsel veri analizini çalıştırır."""
    run_analysis()


if __name__ == "__main__":
    main()
