import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

st.set_page_config(page_title="SPK Pengadaan Bahan - KFB", page_icon="🪵", layout="wide")

st.title("🪵 SPK Pengadaan Bahan Produksi")
st.subheader("Metode Weighted Product (WP) — Kurnia Furniture Bogor")
st.markdown("---")

# ── LOAD DATA ──
@st.cache_data
def load_data():
    df = pd.read_csv("SPK_pengadaan_bahan_data_awal.csv")
    df.columns = ['Kode', 'Nama_Bahan', 'C1_Harga', 'C2_Stok', 'C3_Pemakaian', 'Satuan']
    df['C4_Urgensi'] = (df['C3_Pemakaian'] / df['C2_Stok']).round(4)
    return df

df = load_data()

# ── SIDEBAR BOBOT ──
st.sidebar.header("⚖️ Pengaturan Bobot Kriteria")
st.sidebar.markdown("Total bobot harus = 1.00")

w1 = st.sidebar.slider("C1 - Harga Referensi (Cost)", 0.0, 1.0, 0.20, 0.05)
w2 = st.sidebar.slider("C2 - Stok Gudang (Cost)", 0.0, 1.0, 0.35, 0.05)
w3 = st.sidebar.slider("C3 - Pemakaian (Benefit)", 0.0, 1.0, 0.25, 0.05)
w4 = st.sidebar.slider("C4 - Urgensi (Benefit)", 0.0, 1.0, 0.20, 0.05)

total_bobot = round(w1 + w2 + w3 + w4, 2)
if abs(total_bobot - 1.0) > 0.01:
    st.sidebar.error(f"⚠️ Total bobot = {total_bobot} (Harus = 1.00!)")
else:
    st.sidebar.success(f"✅ Total bobot = {total_bobot}")

bobot = {'C1_Harga': w1, 'C2_Stok': w2, 'C3_Pemakaian': w3, 'C4_Urgensi': w4}
tipe  = {'C1_Harga': 'cost', 'C2_Stok': 'cost', 'C3_Pemakaian': 'benefit', 'C4_Urgensi': 'benefit'}

# ── TAB ──
tab1, tab2, tab3, tab4 = st.tabs(["📋 Data Awal", "🔢 Perhitungan WP", "🏆 Hasil Ranking", "📊 Visualisasi"])

with tab1:
    st.subheader("📋 Data Awal Material Produksi")
    st.dataframe(df[['Kode','Nama_Bahan','C1_Harga','C2_Stok','C3_Pemakaian','C4_Urgensi','Satuan']]
                 .rename(columns={
                     'Nama_Bahan':'Nama Bahan',
                     'C1_Harga':'Harga (Rp)',
                     'C2_Stok':'Stok (Unit)',
                     'C3_Pemakaian':'Pemakaian/Bln',
                     'C4_Urgensi':'Urgensi'
                 }), use_container_width=True)
    st.info(f"Total: **{len(df)} bahan** produksi")

    st.subheader("⚖️ Bobot Kriteria yang Digunakan")
    df_bobot = pd.DataFrame({
        'Kode': list(bobot.keys()),
        'Nama Kriteria': ['Harga Referensi','Stok Gudang','Pemakaian/Bln','Urgensi (Pemakaian/Stok)'],
        'Tipe': [t.upper() for t in tipe.values()],
        'Bobot': list(bobot.values())
    })
    st.dataframe(df_bobot, use_container_width=True)

with tab2:
    st.subheader("🔢 Normalisasi Nilai")

    df_norm = df[['Kode','Nama_Bahan']].copy()
    for k, t in tipe.items():
        nilai = df[k]
        if t == 'cost':
            df_norm[f'N_{k}'] = (nilai.min() / nilai).round(4)
        else:
            df_norm[f'N_{k}'] = (nilai / nilai.max()).round(4)

    st.dataframe(df_norm.rename(columns={'Nama_Bahan':'Nama Bahan'}), use_container_width=True)

    st.subheader("🧮 Nilai Vektor S")
    df_s = df_norm[['Kode','Nama_Bahan']].copy()
    nilai_s = np.ones(len(df))
    for k, w in bobot.items():
        nilai_s *= df_norm[f'N_{k}'].values ** w
    df_s['Nilai_S'] = nilai_s.round(6)
    st.dataframe(df_s.rename(columns={'Nama_Bahan':'Nama Bahan'}), use_container_width=True)
    st.info(f"∑ Total Nilai S = **{df_s['Nilai_S'].sum():.6f}**")

with tab3:
    st.subheader("🏆 Hasil Perankingan")

    total_s = df_s['Nilai_S'].sum()
    df_s['Nilai_V'] = (df_s['Nilai_S'] / total_s).round(6)
    df_s['Ranking'] = df_s['Nilai_V'].rank(ascending=False, method='min').astype(int)

    def kategori(rank):
        if rank <= 3:    return '🔴 Sangat Prioritas'
        elif rank <= 7:  return '🟠 Prioritas'
        elif rank <= 11: return '🟡 Menengah'
        else:            return '🟢 Normal'

    df_s['Rekomendasi'] = df_s['Ranking'].apply(kategori)

    df_final = df[['Kode','Nama_Bahan','C1_Harga','C2_Stok','C3_Pemakaian','C4_Urgensi','Satuan']].merge(
        df_s[['Kode','Nilai_S','Nilai_V','Ranking','Rekomendasi']], on='Kode'
    ).sort_values('Ranking').reset_index(drop=True)

    st.dataframe(df_final[['Ranking','Kode','Nama_Bahan','C1_Harga','C2_Stok',
                            'C3_Pemakaian','C4_Urgensi','Nilai_S','Nilai_V','Rekomendasi']]
                 .rename(columns={'Nama_Bahan':'Nama Bahan','C1_Harga':'Harga (Rp)',
                                  'C2_Stok':'Stok','C3_Pemakaian':'Pemakaian/Bln',
                                  'C4_Urgensi':'Urgensi','Nilai_S':'Nilai S','Nilai_V':'Nilai V'}),
                 use_container_width=True)

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("🔴 Sangat Prioritas", len(df_final[df_final['Ranking'] <= 3]))
    col2.metric("🟠 Prioritas", len(df_final[(df_final['Ranking'] > 3) & (df_final['Ranking'] <= 7)]))
    col3.metric("🟡 Menengah", len(df_final[(df_final['Ranking'] > 7) & (df_final['Ranking'] <= 11)]))
    col4.metric("🟢 Normal", len(df_final[df_final['Ranking'] > 11]))

    st.subheader("🔴 Bahan yang Harus Segera Diadakan (Top 3)")
    top3 = df_final[df_final['Ranking'] <= 3]
    for _, row in top3.iterrows():
        st.error(f"**#{row['Ranking']} {row['Kode']} - {row['Nama_Bahan']}** | "
                 f"Harga: Rp{row['C1_Harga']:,} | Stok: {row['C2_Stok']} {row['Satuan']} | "
                 f"Pemakaian: {row['C3_Pemakaian']} {row['Satuan']}/bln | Nilai V: {row['Nilai_V']:.6f}")

    # Download
    csv = df_final.to_csv(index=False).encode('utf-8')
    st.download_button("⬇️ Download Hasil (CSV)", csv, "Hasil_SPK_WP_KFB.csv", "text/csv")

with tab4:
    st.subheader("📊 Visualisasi Hasil")

    color_map = {
        '🔴 Sangat Prioritas': '#e74c3c',
        '🟠 Prioritas'       : '#e67e22',
        '🟡 Menengah'        : '#f1c40f',
        '🟢 Normal'          : '#2ecc71',
    }
    colors = df_final['Rekomendasi'].map(color_map)

    fig, axes = plt.subplots(1, 2, figsize=(16, 7))
    fig.suptitle('SPK Pengadaan Bahan - Metode Weighted Product\nKurnia Furniture Bogor',
                 fontsize=13, fontweight='bold')

    ax1 = axes[0]
    bars = ax1.barh(df_final['Nama_Bahan'][::-1], df_final['Nilai_V'][::-1],
                    color=colors[::-1].values, edgecolor='white', linewidth=0.5)
    ax1.set_xlabel('Nilai V (Weighted Product)', fontsize=11)
    ax1.set_title('Ranking Prioritas Pengadaan Bahan', fontsize=11, fontweight='bold')
    ax1.tick_params(axis='y', labelsize=9)
    for bar, val in zip(bars, df_final['Nilai_V'][::-1]):
        ax1.text(bar.get_width() + 0.0001, bar.get_y() + bar.get_height()/2,
                 f'{val:.5f}', va='center', ha='left', fontsize=8)
    patches = [mpatches.Patch(color=v, label=k) for k, v in color_map.items()]
    ax1.legend(handles=patches, loc='lower right', fontsize=8)

    ax2 = axes[1]
    kat_count  = df_final['Rekomendasi'].value_counts()
    kat_colors = [color_map.get(k, '#95a5a6') for k in kat_count.index]
    ax2.pie(kat_count.values, labels=kat_count.index, colors=kat_colors,
            autopct='%1.0f%%', startangle=90, explode=[0.05]*len(kat_count),
            textprops={'fontsize': 10})
    ax2.set_title('Distribusi Kategori Rekomendasi', fontsize=11, fontweight='bold')

    plt.tight_layout()
    st.pyplot(fig)
