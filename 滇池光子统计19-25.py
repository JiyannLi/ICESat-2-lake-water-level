import os
import h5py
import pandas as pd
import numpy as np

# =========================
# 1. 基础配置
# =========================

BEAMS = ["gt1l", "gt1r", "gt2l", "gt2r", "gt3l", "gt3r"]

rows = []


def count_raw_photons_from_h5_folder(folder_path):
    """
    统计 H5 文件中尚未经过任何筛选的原始光子数。
    这里以 segment_lat / segment_lon / segment_apparent_ht 同时存在为有效记录。
    """
    if not os.path.exists(folder_path):
        print(f"⚠️ ATL13 文件夹不存在：{folder_path}")
        return 0, 0

    h5_files = sorted([f for f in os.listdir(folder_path) if f.endswith(".h5")])

    total_raw_photons = 0
    valid_h5_count = 0

    for file in h5_files:
        full_path = os.path.join(folder_path, file)

        try:
            with h5py.File(full_path, "r") as f:
                file_count = 0

                for beam in BEAMS:
                    group_lat = f"{beam}/segment_lat"
                    group_lon = f"{beam}/segment_lon"
                    group_h = f"{beam}/segment_apparent_ht"

                    if all(k in f for k in [group_lat, group_lon, group_h]):
                        n = len(f[group_lat][:])
                        file_count += n

                if file_count > 0:
                    valid_h5_count += 1
                    total_raw_photons += file_count

        except Exception as e:
            print(f"⚠️ 读取失败：{full_path}，原因：{e}")

    return valid_h5_count, total_raw_photons


def safe_read_csv(path):
    if os.path.exists(path):
        return pd.read_csv(path)
    return pd.DataFrame()


def collect_one_year_dianchi(year):
    """
    统计滇池某一年的 ATL13 数据量。
    2019-2024 使用草海批量处理结果；
    2025 使用实测验证垂向基准统一版结果。
    """

    # 1. 原始 H5 路径
    h5_folder = rf"D:\IceSat2-xin\{year}\dianchi-xin"
    atl13_file_count, raw_h5_photon_count = count_raw_photons_from_h5_folder(h5_folder)

    # 2. 中间结果路径
    if year <= 2024:
        year_dir = rf"D:\graduation\BatchValidation_CaohaiTest_2019_2024\Dianchi\{year}"

        raw_points_csv = os.path.join(year_dir, f"Dianchi_{year}_points_watnet_raw.csv")
        after_points_csv = os.path.join(year_dir, f"Dianchi_{year}_points_after_caohai_filter.csv")
        removed_points_csv = os.path.join(year_dir, f"Dianchi_{year}_points_removed_caohai_bbox.csv")
        overpass_csv = os.path.join(year_dir, f"Dianchi_{year}_overpass_after_caohai_filter.csv")

    else:
        year_dir = r"D:\graduation\Dianchi_2025_InsituValidation_DatumUnified"

        raw_points_csv = os.path.join(year_dir, "Dianchi_2025_points_watnet_raw.csv")
        after_points_csv = os.path.join(year_dir, "Dianchi_2025_points_after_caohai_filter.csv")
        removed_points_csv = os.path.join(year_dir, "Dianchi_2025_points_removed_caohai_bbox.csv")
        overpass_csv = os.path.join(year_dir, "Dianchi_2025_overpass_after_caohai_filter.csv")

    raw_points = safe_read_csv(raw_points_csv)
    after_points = safe_read_csv(after_points_csv)
    removed_points = safe_read_csv(removed_points_csv)
    overpass = safe_read_csv(overpass_csv)

    # 3. 统计结果
    boundary_photon_count = len(raw_points)
    spatial_optimized_count = len(after_points)
    caohai_removed_count = len(removed_points)

    if not overpass.empty and "point_count_total" in overpass.columns:
        valid_surface_photon_count = int(overpass["point_count_total"].sum())
        valid_overpass_count = len(overpass)
    else:
        valid_surface_photon_count = 0
        valid_overpass_count = 0

    return {
        "湖泊": "滇池",
        "年份": year,
        "ATL13文件数": atl13_file_count,
        "H5原始光子数": raw_h5_photon_count,
        "边界内光子数": boundary_photon_count,
        "空间优化后光子数": spatial_optimized_count,
        "草海剔除光子数": caohai_removed_count,
        "有效水面光子数": valid_surface_photon_count,
        "有效过境次数": valid_overpass_count
    }


# =========================
# 2. 批量统计滇池 2019-2025
# =========================

for year in range(2019, 2026):
    print(f"正在统计 {year} 年滇池 ATL13 数据量...")
    row = collect_one_year_dianchi(year)
    rows.append(row)

summary_df = pd.DataFrame(rows)

# 增加几个比例字段，方便分析，可用于论文但不一定放表中
summary_df["边界筛选保留率"] = summary_df["边界内光子数"] / summary_df["H5原始光子数"]
summary_df["空间优化保留率"] = summary_df["空间优化后光子数"] / summary_df["H5原始光子数"]
summary_df["最终有效光子率"] = summary_df["有效水面光子数"] / summary_df["H5原始光子数"]

# =========================
# 3. 输出
# =========================

out_csv = r"D:\graduation\Dianchi_2019_2025_ATL13_data_statistics_with_raw_photons.csv"
summary_df.to_csv(out_csv, index=False, encoding="utf-8-sig")

print("\n===== 滇池 2019-2025 ICESat-2 ATL13 数据统计 =====")
print(summary_df)
print(f"\n✅ 统计表已输出：{out_csv}")