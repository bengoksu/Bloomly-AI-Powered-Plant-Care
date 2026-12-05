"""Sulama veri seti için yeniden kullanılabilir ön işleme fonksiyonları."""

from pathlib import Path

import pandas as pd


AI_DIRECTORY = Path(__file__).resolve().parents[1]
DEFAULT_DATASET_PATH = AI_DIRECTORY / "datasets" / "irrigation.xlsx"

SENSOR_COLUMNS = [
    "Temperature_C",
    "Humidity_pct",
    "Soil_Moisture_pct",
    "Light_Intensity",
]

FEATURE_COLUMNS = [
    "Previous_Temperature_C",
    "Previous_Humidity_pct",
    "Previous_Soil_Moisture_pct",
    "Previous_Light_Intensity",
]

TARGET_COLUMN = "Irrigation_Start"

REQUIRED_COLUMNS = [
    "Timestamp",
    *SENSOR_COLUMNS,
    "Pump_Status",
]


def load_dataset(file_path: Path | str = DEFAULT_DATASET_PATH) -> pd.DataFrame:
    """Excel veri setini okur, tarihleri dönüştürür ve kronolojik sıralar."""
    dataset_path = Path(file_path)

    if not dataset_path.exists():
        raise FileNotFoundError(f"Veri seti bulunamadı: {dataset_path}")

    dataframe = pd.read_excel(dataset_path)

    missing_columns = [
        column for column in REQUIRED_COLUMNS if column not in dataframe.columns
    ]
    if missing_columns:
        raise ValueError(
            "Veri setinde gerekli sütunlar eksik: " + ", ".join(missing_columns)
        )

    dataframe = dataframe.copy()
    dataframe["Timestamp"] = pd.to_datetime(dataframe["Timestamp"])
    return dataframe.sort_values("Timestamp").reset_index(drop=True)


def add_lagged_features(dataframe: pd.DataFrame) -> pd.DataFrame:
    """Pompa ve sensörlerin bir önceki kayıttaki değerlerini oluşturur."""
    featured_dataframe = dataframe.copy()
    featured_dataframe["Previous_Pump_Status"] = featured_dataframe[
        "Pump_Status"
    ].shift(1)

    for column in SENSOR_COLUMNS:
        featured_dataframe[f"Previous_{column}"] = featured_dataframe[column].shift(
            1
        )

    return featured_dataframe


def add_irrigation_start_target(dataframe: pd.DataFrame) -> pd.DataFrame:
    """Pompanın 0'dan 1'e geçtiği satırları sulama başlangıcı olarak etiketler."""
    if "Previous_Pump_Status" not in dataframe.columns:
        raise ValueError(
            "Önce add_lagged_features() ile Previous_Pump_Status oluşturulmalı."
        )

    labeled_dataframe = dataframe.copy()
    labeled_dataframe[TARGET_COLUMN] = (
        (labeled_dataframe["Pump_Status"] == 1)
        & (labeled_dataframe["Previous_Pump_Status"] == 0)
    ).astype(int)
    return labeled_dataframe


def clean_missing_values(dataframe: pd.DataFrame) -> pd.DataFrame:
    """Gecikmeli özelliklerin ilk satırda oluşturduğu eksik değerleri temizler."""
    return dataframe.dropna().copy()


def prepare_dataset(
    file_path: Path | str = DEFAULT_DATASET_PATH,
) -> pd.DataFrame:
    """Okuma, sıralama, feature engineering ve temizleme adımlarını uygular."""
    dataframe = load_dataset(file_path)
    dataframe = add_lagged_features(dataframe)
    dataframe = add_irrigation_start_target(dataframe)
    return clean_missing_values(dataframe)


def select_features_and_target(
    processed_dataframe: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.Series]:
    """Model girdilerini (X) ve sulama başlangıcı hedefini (y) seçer."""
    features = processed_dataframe[FEATURE_COLUMNS].copy()
    target = processed_dataframe[TARGET_COLUMN].copy()
    return features, target


def chronological_train_test_split(
    features: pd.DataFrame,
    target: pd.Series,
    train_ratio: float = 0.8,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """Veriyi karıştırmadan kronolojik eğitim ve test kümelerine ayırır."""
    if len(features) != len(target):
        raise ValueError("X ve y aynı sayıda kayıt içermeli.")
    if not 0 < train_ratio < 1:
        raise ValueError("train_ratio 0 ile 1 arasında olmalı.")

    split_index = int(len(features) * train_ratio)

    x_train = features.iloc[:split_index].copy()
    x_test = features.iloc[split_index:].copy()
    y_train = target.iloc[:split_index].copy()
    y_test = target.iloc[split_index:].copy()

    return x_train, x_test, y_train, y_test


def prepare_training_data(
    file_path: Path | str = DEFAULT_DATASET_PATH,
    train_ratio: float = 0.8,
) -> tuple[
    pd.DataFrame,
    pd.DataFrame,
    pd.Series,
    pd.Series,
    pd.DataFrame,
]:
    """İşlenmiş veriyle birlikte kronolojik eğitim/test kümelerini döndürür."""
    processed_dataframe = prepare_dataset(file_path)
    features, target = select_features_and_target(processed_dataframe)
    x_train, x_test, y_train, y_test = chronological_train_test_split(
        features,
        target,
        train_ratio,
    )
    return x_train, x_test, y_train, y_test, processed_dataframe


def print_preprocessing_summary(
    processed_dataframe: pd.DataFrame,
    x_train: pd.DataFrame,
    x_test: pd.DataFrame,
    y_train: pd.Series,
    y_test: pd.Series,
) -> None:
    """Ön işleme ve kronolojik ayrım sonuçlarını okunabilir biçimde yazdırır."""
    split_index = len(x_train)

    print("\n--- ÖN İŞLEME SONRASI BOYUT ---")
    print(processed_dataframe.shape)

    print("\n--- FEATURES (X) ---")
    print(x_train.head())

    print("\n--- EĞİTİM VERİLERİ ---")
    print("X_train:", x_train.shape)
    print("y_train:", y_train.shape)

    print("\n--- TEST VERİLERİ ---")
    print("X_test:", x_test.shape)
    print("y_test:", y_test.shape)

    print("\n--- HEDEF DEĞİŞKEN DAĞILIMI ---")
    print(processed_dataframe[TARGET_COLUMN].value_counts())

    print("\n--- EĞİTİM SINIF DAĞILIMI ---")
    print(y_train.value_counts())

    print("\n--- TEST SINIF DAĞILIMI ---")
    print(y_test.value_counts())

    print("\n--- TARİH ARALIKLARI ---")
    print("Eğitim başlangıcı:", processed_dataframe["Timestamp"].iloc[0])
    print(
        "Eğitim bitişi:",
        processed_dataframe["Timestamp"].iloc[split_index - 1],
    )
    print("Test başlangıcı:", processed_dataframe["Timestamp"].iloc[split_index])
    print("Test bitişi:", processed_dataframe["Timestamp"].iloc[-1])


def main() -> None:
    """Ön işleme hattını çalıştırır ve beklenen veri boyutlarını gösterir."""
    x_train, x_test, y_train, y_test, processed_dataframe = prepare_training_data()
    print_preprocessing_summary(
        processed_dataframe,
        x_train,
        x_test,
        y_train,
        y_test,
    )


if __name__ == "__main__":
    main()
