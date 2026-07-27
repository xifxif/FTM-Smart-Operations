import pandas as pd

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 1000)

df = pd.read_excel(
    "uploads/DATA_VALIDASI_FTM_TASIKMALAYA_2026.xlsx",
    sheet_name="TSM New"
)

# tampilkan baris ke-155 (sesuaikan jika perlu)
print(df.iloc[154])