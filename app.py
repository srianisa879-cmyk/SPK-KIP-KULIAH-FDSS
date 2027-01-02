import streamlit as st
import sqlite3
import os
import pandas as pd
import hashlib
import copy
from io import BytesIO
from fdss_engine import evaluate_applicant, load_rules
import plotly.express as px

# ==========================================
# KONFIGURASI APLIKASI
# ==========================================

st.set_page_config(
    page_title="SPK KIP Kuliah - Universitas Lembah Dempo",
    page_icon="🎓",
    layout="wide"
)


# ==========================================
# TEMA VISUAL LAVENDER & EMAS
# ==========================================

st.markdown("""
<style>
:root {
    --lavender: #8B6BB1;
    --lavender-dark: #49345F;
    --lavender-soft: #F3EEF8;
    --gold: #C9A24A;
    --ink: #28304B;
}
.stApp {
    background: linear-gradient(135deg, #FCFAFE 0%, #F7F3FA 52%, #FFFDF8 100%);
    color: var(--ink);
}
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #F4EFF9 0%, #FBF9FD 72%, #FFFDF8 100%);
    border-right: 1px solid #E5DCEC;
}
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 { color: var(--lavender-dark); }
[data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid #E8E0EF;
    border-bottom: 3px solid var(--gold);
    border-radius: 16px;
    padding: 16px 18px;
    box-shadow: 0 5px 18px rgba(73, 52, 95, 0.06);
}
[data-testid="stMetricLabel"] { color: #766783; }
[data-testid="stMetricValue"] { color: var(--ink); }
.stButton > button, .stDownloadButton > button {
    border-radius: 11px;
    border: 1px solid #BCA8D1;
    background: #FFFFFF;
    color: #49345F;
    font-weight: 600;
}
.stButton > button:hover, .stDownloadButton > button:hover {
    border-color: #C9A24A;
    color: #49345F;
    background: #FBF7EF;
}
[data-testid="stForm"] {
    border: 1px solid #E8E0EF;
    border-radius: 14px;
    background: rgba(255,255,255,.78);
}
hr { border-color: #E7DEED; }
.analytics-hero {
    padding: 25px 28px;
    border-radius: 20px;
    color: white;
    background: linear-gradient(115deg, #49345F 0%, #765B94 65%, #A68AB8 100%);
    border-left: 6px solid #D5B45F;
    box-shadow: 0 12px 28px rgba(73,52,95,.13);
    margin: 8px 0 22px 0;
}
.analytics-hero h2 { color: white; margin: 0 0 7px 0; }
.analytics-hero p { color: #F2EAF8; margin: 0; }
.analytics-note {
    background: #F5F0F9;
    border: 1px solid #E5D9EF;
    border-radius: 12px;
    padding: 12px 15px;
    color: #59466B;
    margin: 8px 0 18px 0;
}
</style>
""", unsafe_allow_html=True)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

PUBLIC_DB_PATH = os.path.join(
    BASE_DIR,
    "data_kip_publik.db"
)

OPERATIONAL_DB_PATH = os.path.join(
    BASE_DIR,
    "data_kip_operasional.db"
)

def get_public_connection():
    return sqlite3.connect(PUBLIC_DB_PATH)

def get_operational_connection():
    return sqlite3.connect(OPERATIONAL_DB_PATH)


# ==========================================
# DATA ANALITIK AGREGAT (TANPA IDENTITAS)
# ==========================================

ANALYTICS_PALETTE = [
    "#6F4B8B", "#9B7DB8", "#C7B2D8", "#D1AE59",
    "#8E789F", "#B7A2C8", "#E1D4EA", "#A98B45"
]


def load_analytics_data():
    """Mengambil kolom analitik saja; tidak mengambil NIK/nama/nomor pendaftaran."""
    if not os.path.exists(OPERATIONAL_DB_PATH):
        return pd.DataFrame()

    conn = get_operational_connection()
    try:
        return pd.read_sql_query("""
            SELECT
                p.prodi,
                p.desil_dtsen,
                p.jarak_pusat_kota_km,
                p.penghasilan_ayah,
                h.skor_pakar,
                h.indeks_fuzzy,
                h.kategori_keputusan,
                h.flag_gugur
            FROM calon_pendaftar p
            LEFT JOIN hasil_evaluasi_fdss h
                ON p.no_pendaftaran = h.no_pendaftaran
        """, conn)
    finally:
        conn.close()


def render_public_analytics():
    """Menampilkan delapan visualisasi statistik dari data agregat FDSS."""
    st.markdown("""
    <div class="analytics-hero">
      <h2>✦ Pusat Analitik & Visualisasi FDSS</h2>
      <p>Eksplorasi statistik pendaftar, hasil evaluasi, dan karakteristik data seleksi.</p>
    </div>
    """, unsafe_allow_html=True)

    df = load_analytics_data()
    if df.empty:
        st.info("Data analitik belum tersedia. Pastikan database operasional dan hasil evaluasi sudah tersedia.")
        return

    for col in ["skor_pakar", "indeks_fuzzy", "jarak_pusat_kota_km"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    df["desil_dtsen"] = df["desil_dtsen"].fillna("Tidak tersedia").astype(str)
    df["prodi"] = df["prodi"].fillna("Tidak tersedia").astype(str)
    df["kategori_keputusan"] = df["kategori_keputusan"].fillna("Belum Dievaluasi").astype(str)

    st.markdown("<div class='analytics-note'>Visualisasi dihitung dari data agregat. Identitas pendaftar, NIK, dan nomor pendaftaran tidak ditampilkan pada bagian analitik publik.</div>", unsafe_allow_html=True)

    # Ringkasan analitik
    total_data = len(df)
    jumlah_dinilai = int(df["indeks_fuzzy"].notna().sum())
    rerata = df["indeks_fuzzy"].mean()
    jumlah_lolos = int((pd.to_numeric(df["flag_gugur"], errors="coerce").fillna(1) == 0).sum())
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Data Terbaca", total_data)
    k2.metric("Sudah Dievaluasi", jumlah_dinilai)
    k3.metric("Rata-rata Indeks Fuzzy", "—" if pd.isna(rerata) else f"{rerata:.4f}")
    k4.metric("Memenuhi Veto Rule", jumlah_lolos)

    st.divider()
    kiri, kanan = st.columns(2)

    # 1. Distribusi program studi
    with kiri:
        st.markdown("#### 1. Komposisi Pendaftar per Program Studi")
        prodi = df.groupby("prodi", dropna=False).size().reset_index(name="Jumlah")
        fig = px.pie(prodi, names="prodi", values="Jumlah", hole=0.56,
                     color_discrete_sequence=ANALYTICS_PALETTE)
        fig.update_traces(textposition="inside", textinfo="percent+label")
        fig.update_layout(margin=dict(t=15,b=10,l=5,r=5), legend_title_text="Program Studi")
        st.plotly_chart(fig, use_container_width=True)

    # 2. Sebaran desil
    with kanan:
        st.markdown("#### 2. Sebaran Pendaftar Berdasarkan Desil DTSEN")
        urutan_desil = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "Tidak tersedia"]
        desil = df["desil_dtsen"].value_counts().reindex(urutan_desil, fill_value=0).rename_axis("Desil").reset_index(name="Jumlah")
        desil = desil[desil["Jumlah"] > 0]
        fig = px.bar(desil, x="Desil", y="Jumlah", text="Jumlah",
                     color="Jumlah", color_continuous_scale=["#E8DFF0", "#765B94", "#49345F"])
        fig.update_traces(textposition="outside")
        fig.update_layout(coloraxis_showscale=False, margin=dict(t=15,b=10,l=5,r=5))
        st.plotly_chart(fig, use_container_width=True)

    kiri, kanan = st.columns(2)

    # 3. Histogram indeks fuzzy
    with kiri:
        st.markdown("#### 3. Distribusi Indeks Kelayakan Fuzzy")
        nilai = df.dropna(subset=["indeks_fuzzy"])
        if not nilai.empty:
            fig = px.histogram(nilai, x="indeks_fuzzy", nbins=12,
                               color_discrete_sequence=["#8B6BB1"])
            fig.update_layout(xaxis_title="Indeks Fuzzy", yaxis_title="Jumlah Pendaftar",
                              bargap=0.12, margin=dict(t=15,b=10,l=5,r=5))
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Belum tersedia indeks fuzzy untuk divisualisasikan.")

    # 4. Keputusan menurut desil
    with kanan:
        st.markdown("#### 4. Pemetaan Keputusan FDSS per Desil")
        silang = df.groupby(["desil_dtsen", "kategori_keputusan"]).size().reset_index(name="Jumlah")
        fig = px.bar(silang, x="desil_dtsen", y="Jumlah", color="kategori_keputusan",
                     barmode="stack", color_discrete_sequence=ANALYTICS_PALETTE)
        fig.update_layout(xaxis_title="Desil DTSEN", yaxis_title="Jumlah Pendaftar",
                          legend_title_text="Keputusan", margin=dict(t=15,b=10,l=5,r=5))
        st.plotly_chart(fig, use_container_width=True)

    kiri, kanan = st.columns(2)

    # 5. Skor pakar vs indeks fuzzy
    with kiri:
        st.markdown("#### 5. Hubungan Skor Pakar dan Indeks Fuzzy")
        scatter = df.dropna(subset=["skor_pakar", "indeks_fuzzy"])
        if not scatter.empty:
            fig = px.scatter(scatter, x="skor_pakar", y="indeks_fuzzy",
                             color="kategori_keputusan", color_discrete_sequence=ANALYTICS_PALETTE,
                             labels={"skor_pakar":"Skor Pakar", "indeks_fuzzy":"Indeks Fuzzy"},
                             hover_data={"prodi":True, "desil_dtsen":True})
            fig.update_layout(margin=dict(t=15,b=10,l=5,r=5), legend_title_text="Keputusan")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Belum tersedia pasangan skor dan indeks untuk divisualisasikan.")

    # 6. Box plot skor pakar per desil
    with kanan:
        st.markdown("#### 6. Variasi Skor Pakar per Desil")
        box = df.dropna(subset=["skor_pakar"])
        if not box.empty:
            fig = px.box(box, x="desil_dtsen", y="skor_pakar", color="desil_dtsen",
                         color_discrete_sequence=ANALYTICS_PALETTE,
                         labels={"desil_dtsen":"Desil DTSEN", "skor_pakar":"Skor Pakar"})
            fig.update_layout(showlegend=False, margin=dict(t=15,b=10,l=5,r=5))
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Belum tersedia skor pakar untuk divisualisasikan.")

    kiri, kanan = st.columns(2)

    # 7. Jarak pusat kota
    with kiri:
        st.markdown("#### 7. Distribusi Jarak Pusat Kota")
        jarak = df.dropna(subset=["jarak_pusat_kota_km"])
        if not jarak.empty:
            fig = px.histogram(jarak, x="jarak_pusat_kota_km", nbins=10,
                               color_discrete_sequence=["#C9A24A"],
                               labels={"jarak_pusat_kota_km":"Jarak (KM)"})
            fig.update_layout(yaxis_title="Jumlah Pendaftar", margin=dict(t=15,b=10,l=5,r=5))
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Data jarak belum tersedia.")

    # 8. Penghasilan ayah terhadap kategori
    with kanan:
        st.markdown("#### 8. Komposisi Penghasilan Ayah dan Keputusan")
        if "penghasilan_ayah" in df.columns and df["penghasilan_ayah"].notna().any():
            ekonomi = df.groupby(["penghasilan_ayah", "kategori_keputusan"]).size().reset_index(name="Jumlah")
            fig = px.bar(ekonomi, x="penghasilan_ayah", y="Jumlah", color="kategori_keputusan",
                         barmode="stack", color_discrete_sequence=ANALYTICS_PALETTE)
            fig.update_layout(xaxis_title="Kategori Penghasilan Ayah", yaxis_title="Jumlah Pendaftar",
                              legend_title_text="Keputusan", margin=dict(t=15,b=10,l=5,r=5))
            fig.update_xaxes(tickangle=-25)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Data penghasilan ayah belum tersedia.")

    st.divider()
    st.caption("Catatan metodologis: grafik di atas merupakan analisis deskriptif atas data yang tersimpan. Grafik tidak mengubah bobot, aturan veto, hasil evaluasi, atau keputusan resmi FDSS.")

# ==========================================
# SISTEM AUTENTIKASI PENGGUNA
# ==========================================

def hash_pwd(password):
    return hashlib.sha256(
        password.encode("utf-8")
    ).hexdigest()


def verify_login(username, password):

    if not os.path.exists(OPERATIONAL_DB_PATH):
        return None

    conn = get_operational_connection()

    try:
        user = conn.execute(
            """
            SELECT
                user_id,
                username,
                password_hash,
                nama_lengkap,
                role,
                no_pendaftaran
            FROM users
            WHERE username = ?
            """,
            (username,)
        ).fetchone()

        if user is None:
            return None

        password_hash = hash_pwd(password)

        if password_hash == user[2]:
            return {
                "user_id": user[0],
                "username": user[1],
                "nama_lengkap": user[3],
                "role": user[4],
                "no_pendaftaran": user[5]
            }

        return None

    finally:
        conn.close()

# ==========================================
# HALAMAN UTAMA
# ==========================================

st.title("🎓 SPK KIP Kuliah")
st.subheader("Universitas Lembah Dempo")

st.write(
    "Sistem Pendukung Keputusan Penerimaan "
    "KIP Kuliah Berbasis Fuzzy Decision Support System (FDSS)."
)

st.divider()

st.info(
    "Selamat datang di Sistem Informasi KIP Kuliah. "
    "Silakan pilih portal sesuai kebutuhan."
)


# ==========================================
# LOGIN DAN NAVIGASI BERDASARKAN ROLE
# ==========================================

if "user_login" not in st.session_state:
    st.session_state.user_login = None

user = st.session_state.user_login

st.sidebar.divider()

if user is None:

    st.sidebar.subheader("🔐 Login Pengguna")

    with st.sidebar.form("form_login"):

        username_login = st.text_input("Username")

        password_login = st.text_input(
            "Password",
            type="password"
        )

        login_submit = st.form_submit_button(
            "Login",
            use_container_width=True
        )

    if login_submit:

        if not username_login or not password_login:
            st.sidebar.warning(
                "Username dan password wajib diisi."
            )

        else:
            hasil_login = verify_login(
                username_login,
                password_login
            )

            if hasil_login:
                st.session_state.user_login = hasil_login
                st.rerun()

            else:
                st.sidebar.error(
                    "Username atau password salah."
                )

    menu_options = [
        "Beranda",
        "Portal Publik",
        "Portal Pendaftar"
    ]

else:

    st.sidebar.success(
        f"Login: {user['nama_lengkap']}"
    )

    st.sidebar.caption(
        f"Role: {user['role'].upper()}"
    )

    if st.sidebar.button(
        "Logout",
        use_container_width=True
    ):
        st.session_state.user_login = None
        st.rerun()

    if user["role"] == "admin":

        menu_options = [
            "Beranda",
            "Portal Publik",
            "Portal Admin"
        ]

    elif user["role"] == "operator":

        menu_options = [
            "Beranda",
            "Portal Publik",
            "Portal Operator"
        ]

    elif user["role"] == "pendaftar":

        menu_options = [
            "Beranda",
            "Portal Publik",
            "Portal Pendaftar"
        ]

    else:
        st.error("Role pengguna tidak dikenali.")
        st.stop()


menu = st.sidebar.selectbox(
    "Pilih Portal",
    menu_options
)



if menu == "Beranda":

    st.title("🏛️ SPK FDSS KIP Kuliah")
    st.subheader(
        "Universitas Lembah Dempo"
    )

    st.write(
        """
        Selamat datang di Sistem Pendukung Keputusan
        Penerimaan KIP Kuliah menggunakan metode
        Fuzzy Decision Support System (FDSS).

        Sistem ini membantu proses pengolahan data,
        evaluasi kelayakan, dan pemberian rekomendasi
        calon penerima KIP Kuliah.
        """
    )

    st.divider()

    # Ringkasan data dari database publik
    if os.path.exists(PUBLIC_DB_PATH):

        conn = get_public_connection()

        total = pd.read_sql_query(
            "SELECT COUNT(*) AS jumlah FROM calon_pendaftar",
            conn
        ).iloc[0]["jumlah"]

        evaluasi = pd.read_sql_query(
            "SELECT COUNT(*) AS jumlah FROM hasil_evaluasi_fdss",
            conn
        ).iloc[0]["jumlah"]

        penerima = pd.read_sql_query(
            "SELECT COUNT(*) AS jumlah FROM calon_penerima",
            conn
        ).iloc[0]["jumlah"]

        gugur = pd.read_sql_query(
    """
    SELECT COUNT(*) AS jumlah
    FROM hasil_evaluasi_fdss
    WHERE kategori_keputusan = 'TIDAK MEMENUHI SYARAT'
    """,
    conn
).iloc[0]["jumlah"]

        st.subheader("📊 Ringkasan Sistem")

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Total Pendaftar", total)
        col2.metric("Data Dievaluasi", evaluasi)
        col3.metric("Calon Penerima", penerima)
        col4.metric("Gugur Administratif", gugur)

        st.divider()

        st.subheader("📈 Distribusi Keputusan FDSS")

        distribusi = pd.read_sql_query(
            """
            SELECT
                kategori_keputusan,
                COUNT(*) AS jumlah
            FROM hasil_evaluasi_fdss
            GROUP BY kategori_keputusan
            """,
            conn
        )

        if not distribusi.empty:
            grafik_ringkasan = px.bar(
                distribusi,
                x="kategori_keputusan",
                y="jumlah",
                text="jumlah",
                color="kategori_keputusan",
                color_discrete_sequence=ANALYTICS_PALETTE
            )
            grafik_ringkasan.update_traces(textposition="outside")
            grafik_ringkasan.update_layout(
                showlegend=False,
                xaxis_title="Kategori Keputusan",
                yaxis_title="Jumlah Pendaftar",
                margin=dict(t=15, b=10, l=5, r=5)
            )
            st.plotly_chart(grafik_ringkasan, use_container_width=True)

        conn.close()

    else:
        st.warning(
            "Database publik belum tersedia."
        )

    st.divider()

    st.subheader("🧭 Fitur Utama Sistem")

    col1, col2 = st.columns(2)

    with col1:
        st.info(
            "**Portal Publik**\n\n"
            "Melihat informasi dan hasil keputusan sistem."
        )

        st.info(
            "**Portal Pendaftar**\n\n"
            "Melakukan pendaftaran calon penerima KIP Kuliah."
        )

    with col2:
        st.info(
            "**Portal Operator**\n\n"
            "Mengelola dan memverifikasi data pendaftar."
        )

        st.info(
            "**Portal Admin**\n\n"
            "Mengelola pengguna, evaluasi, rekomendasi, "
            "dan penetapan final."
        )

    st.divider()

    st.caption(
        "SPK FDSS KIP Kuliah | Universitas Lembah Dempo"
    )


elif menu == "Portal Publik":

    st.header("🌐 Portal Publik")
    st.write(
        "Informasi statistik dan pencarian status "
        "pendaftaran KIP Kuliah."
    )

    st.divider()

    # MEMERIKSA DATABASE
    if not os.path.exists(PUBLIC_DB_PATH):
        st.error("Database belum tersedia.")
        st.stop()

    conn = get_public_connection()

    
    # 1. Statistik pendaftar
    # Mengambil angka agregat dari database operasional

    if not os.path.exists(OPERATIONAL_DB_PATH):
        st.error("Database operasional belum tersedia.")
        st.stop()

    conn_status = get_operational_connection()

    try:
        statistik = conn_status.execute("""
            SELECT
                COUNT(*) AS total,

                SUM(CASE
                    WHEN status_verifikasi IS NULL
                    OR status_verifikasi = ''
                    OR status_verifikasi IN (
                        'Belum Diverifikasi',
                        'Menunggu Verifikasi'
                    )
                    THEN 1 ELSE 0
                END) AS belum,

                SUM(CASE
                    WHEN status_verifikasi = 'Terverifikasi'
                    THEN 1 ELSE 0
                END) AS sudah,

                SUM(CASE
                    WHEN status_verifikasi = 'Perlu Perbaikan'
                    THEN 1 ELSE 0
                END) AS perbaikan

            FROM calon_pendaftar
        """).fetchone()

        total = statistik[0] or 0
        belum = statistik[1] or 0
        sudah = statistik[2] or 0
        perbaikan = statistik[3] or 0

    finally:
        conn_status.close()


    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Pendaftar", total)
    col2.metric("Belum Diverifikasi", belum)
    col3.metric("Terverifikasi", sudah)
    col4.metric("Perlu Perbaikan", perbaikan)

    st.divider()

    # 2. GRAFIK DISTRIBUSI KEPUTUSAN FDSS
    st.subheader("📈 Distribusi Keputusan FDSS")

    distribusi = pd.read_sql_query("""
        SELECT
            kategori_keputusan,
            COUNT(*) AS jumlah
        FROM hasil_evaluasi_fdss
        GROUP BY kategori_keputusan
        ORDER BY jumlah DESC
    """, conn)

    if not distribusi.empty:
        st.bar_chart(
            distribusi.set_index("kategori_keputusan")
        )
        st.dataframe(
            distribusi,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("Belum ada hasil evaluasi FDSS.")

    st.divider()

    # 3. PUSAT ANALITIK DAN VISUALISASI FDSS
    render_public_analytics()

    st.divider()

    # 4. PENCARIAN STATUS PENDAFTARAN
    st.subheader("🔎 Cari Status Pendaftaran")

    nomor = st.text_input(
        "Masukkan Nomor Pendaftaran",
        placeholder="Contoh: KIP2026-0001"
    )

    if st.button("Cari Status"):
        if not nomor.strip():
            st.warning("Masukkan nomor pendaftaran terlebih dahulu.")
        else:
            hasil = pd.read_sql_query("""
                SELECT
                    p.no_pendaftaran,
                    h.kategori_keputusan,
                    h.indeks_fuzzy
                FROM calon_pendaftar p
                LEFT JOIN hasil_evaluasi_fdss h
                    ON p.no_pendaftaran = h.no_pendaftaran
                WHERE p.no_pendaftaran = ?
            """, conn, params=(nomor.strip(),))

            if hasil.empty:
                st.error("Nomor pendaftaran tidak ditemukan.")
            else:
                data = hasil.iloc[0]

                st.success("Data pendaftaran ditemukan.")

                st.write(
                    "**Nomor Pendaftaran:**",
                    data["no_pendaftaran"]
                )

                if pd.isna(data["kategori_keputusan"]):
                    st.info("Pendaftaran belum dievaluasi.")
                else:
                    st.write(
                        "**Kategori Keputusan:**",
                        data["kategori_keputusan"]
                    )
                    st.write(
                        "**Indeks Fuzzy:**",
                        f"{data['indeks_fuzzy']:.4f}"
                    )

    conn.close()

# ==========================================
# PORTAL PENDAFTAR
# ==========================================

elif menu == "Portal Pendaftar":

    
    # ==========================================
    # DASHBOARD PRIBADI PENDAFTAR
    # ==========================================

    user = st.session_state.user_login

    # Mencegah role lain masuk ke halaman pendaftar
    if user is not None and user["role"] != "pendaftar":
        st.error("Akses ditolak! Halaman ini khusus Pendaftar.")
        st.stop()

    # Jika sudah login sebagai pendaftar
    if user is not None:

        st.title("🎓 Dashboard Pendaftar")

        st.write(
            f"Selamat datang, **{user['nama_lengkap']}**!"
        )

        st.caption(
            "Berikut informasi pendaftaran KIP Kuliah kamu."
        )

        st.divider()

        if not os.path.exists(OPERATIONAL_DB_PATH):
            st.error("Database operasional belum tersedia.")
            st.stop()

        conn = get_operational_connection()

        data = pd.read_sql_query(
            """
            SELECT
                p.no_pendaftaran,
                p.nama_siswa,
                p.asal_sekolah,
                p.prodi,
                p.status_verifikasi,
                p.catatan_operator,
                h.kategori_keputusan,
                h.indeks_fuzzy
            FROM calon_pendaftar p
            LEFT JOIN hasil_evaluasi_fdss h
                ON p.no_pendaftaran = h.no_pendaftaran
            WHERE p.no_pendaftaran = ?
            """,
            conn,
            params=(user["no_pendaftaran"],)
        )

        conn.close()

        if data.empty:
            st.warning(
                "Data pendaftaran tidak ditemukan."
            )
            st.stop()

        pendaftar = data.iloc[0]

        # IDENTITAS PENDAFTAR
        st.subheader("📋 Identitas Pendaftar")

        col1, col2 = st.columns(2)

        col1.write(
            f"**Nama:** {pendaftar['nama_siswa']}"
        )

        col1.write(
            f"**Nomor Pendaftaran:** "
            f"{pendaftar['no_pendaftaran']}"
        )

        col2.write(
            f"**Asal Sekolah:** {pendaftar['asal_sekolah']}"
        )

        col2.write(
            f"**Program Studi:** {pendaftar['prodi']}"
        )

        st.divider()

        # STATUS VERIFIKASI
        st.subheader("🔎 Status Verifikasi")

        status_verifikasi = pendaftar["status_verifikasi"]

        if pd.isna(status_verifikasi) or not status_verifikasi:
            status_verifikasi = "Belum Diverifikasi"

        st.info(
            f"Status berkas: **{status_verifikasi}**"
        )

        catatan = pendaftar["catatan_operator"]

        if pd.notna(catatan) and str(catatan).strip():
            st.write("**Catatan Operator:**")
            st.warning(str(catatan))
        else:
            st.caption("Belum ada catatan dari operator.")

        st.divider()

        # HASIL EVALUASI FDSS
        st.subheader("📊 Hasil Evaluasi FDSS")

        kategori = pendaftar["kategori_keputusan"]
        indeks = pendaftar["indeks_fuzzy"]

        if pd.isna(kategori):
            st.info("Data belum menjalani evaluasi FDSS.")
        else:
            col1, col2 = st.columns(2)

            col1.metric(
                "Kategori Keputusan",
                str(kategori)
            )

            if pd.notna(indeks):
                col2.metric(
                    "Indeks Fuzzy",
                    f"{float(indeks):.4f}"
                )

        st.divider()

        st.caption(
            "SPK FDSS KIP Kuliah | Universitas Lembah Dempo"
        )

        # Menghentikan eksekusi agar dashboard
        # tidak dilanjutkan ke formulir registrasi.
        st.stop()


    st.header("📝 Portal Pendaftar")
    st.write(
        "Formulir pendaftaran calon mahasiswa "
        "penerima KIP Kuliah."
    )

    st.divider()

    if not os.path.exists(OPERATIONAL_DB_PATH):
        st.error("Database operasional belum tersedia.")
        st.stop()

    conn = get_operational_connection()

    st.subheader("📋 Formulir Registrasi")

    with st.form("form_registrasi"):

        st.markdown("**A. Identitas Calon Mahasiswa**")

        nama = st.text_input("Nama Lengkap")
        nik = st.text_input("NIK", max_chars=16)
        sekolah = st.text_input("Asal Sekolah")

        prodi = st.selectbox(
            "Program Studi",
            [
                "Informatika",
                "Sistem Informasi",
                "Manajemen",
                "Akuntansi",
                "Bisnis Digital"
            ]
        )

        st.markdown("**B. Informasi Awal**")

        username = st.text_input("Username")
        password = st.text_input(
            "Password",
            type="password"
        )

        konfirmasi = st.text_input(
            "Konfirmasi Password",
            type="password"
        )

        submit = st.form_submit_button(
            "Daftar Sekarang"
        )

    if submit:

        if not nama or not nik or not sekolah:
            st.warning("Lengkapi identitas terlebih dahulu.")

        elif len(nik) != 16 or not nik.isdigit():
            st.warning("NIK harus terdiri dari 16 angka.")

        elif not username or not password:
            st.warning("Username dan password wajib diisi.")

        elif password != konfirmasi:
            st.error("Konfirmasi password tidak cocok.")

        else:
            import hashlib
            from datetime import datetime

            nomor = (
                "KIP2027-"
                + datetime.now().strftime("%Y%m%d%H%M%S")
            )

            password_hash = hashlib.sha256(
                password.encode()
            ).hexdigest()

            try:

                conn.execute("""
                    INSERT INTO calon_pendaftar (
                        no_pendaftaran,
                        nik,
                        nama_siswa,
                        asal_sekolah,
                        prodi,
                        updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    nomor,
                    nik,
                    nama,
                    sekolah,
                    prodi,
                    datetime.now().isoformat()
                ))

                conn.execute("""
                    INSERT INTO users (
                        username,
                        password_hash,
                        nama_lengkap,
                        role,
                        no_pendaftaran,
                        created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    username,
                    password_hash,
                    nama,
                    "pendaftar",
                    nomor,
                    datetime.now().isoformat()
                ))

                conn.commit()

                st.success(
                    "Registrasi berhasil!"
                )

                st.info(
                    f"Nomor pendaftaran kamu: {nomor}"
                )

            except sqlite3.IntegrityError:
                conn.rollback()
                st.error(
                    "Username atau NIK sudah terdaftar."
                )

    conn.close()


elif menu == "Portal Operator":

    if (
        st.session_state.user_login is None
        or st.session_state.user_login["role"] != "operator"
    ):
        st.error("Akses ditolak! Halaman ini khusus Operator.")
        st.stop()

    st.title("🧑‍💼 Portal Operator")
    st.write("Kelola dan verifikasi data calon penerima KIP Kuliah.")

    if not os.path.exists(OPERATIONAL_DB_PATH):
        st.error("Database operasional belum tersedia.")
    else:
        conn = get_operational_connection()

        # 1. Statistik pendaftar
        total = pd.read_sql_query(
            "SELECT COUNT(*) AS jumlah FROM calon_pendaftar",
            conn
        ).iloc[0]["jumlah"]

        belum = pd.read_sql_query(
            """SELECT COUNT(*) AS jumlah
               FROM calon_pendaftar
               WHERE status_verifikasi IS NULL
               OR status_verifikasi = ''
               OR status_verifikasi = 'Belum Diverifikasi'""",
            conn
        ).iloc[0]["jumlah"]

        sudah = pd.read_sql_query(
            """SELECT COUNT(*) AS jumlah
               FROM calon_pendaftar
               WHERE status_verifikasi = 'Terverifikasi'""",
            conn
        ).iloc[0]["jumlah"]

        col1, col2, col3 = st.columns(3)
        col1.metric("Total Pendaftar", total)
        col2.metric("Belum Diverifikasi", belum)
        col3.metric("Terverifikasi", sudah)

        st.divider()

        # 2. Pencarian pendaftar
        st.subheader("Daftar Calon Pendaftar")

        pencarian = st.text_input(
            "Cari berdasarkan nama atau nomor pendaftaran"
        )

        query = """
            SELECT
                no_pendaftaran,
                nama_siswa,
                asal_sekolah,
                prodi,
                status_verifikasi
            FROM calon_pendaftar
        """

        if pencarian:
            query += """
                WHERE no_pendaftaran LIKE ?
                OR nama_siswa LIKE ?
            """
            parameter = (
                f"%{pencarian}%",
                f"%{pencarian}%"
            )
            data = pd.read_sql_query(query, conn, params=parameter)
        else:
            data = pd.read_sql_query(query, conn)

        st.dataframe(data, use_container_width=True, hide_index=True)

        st.divider()

        # 3. Detail dan verifikasi
        st.subheader("Verifikasi Data Pendaftar")

        if not data.empty:
            pilihan = st.selectbox(
                "Pilih nomor pendaftaran",
                data["no_pendaftaran"].tolist()
            )

            detail = pd.read_sql_query(
                """SELECT * FROM calon_pendaftar
                   WHERE no_pendaftaran = ?""",
                conn,
                params=(pilihan,)
            )

            st.write("### Detail Pendaftar")
            st.dataframe(
                detail.T.rename(columns={0: "Informasi"}),
                use_container_width=True
            )

            status_lama = detail.iloc[0]["status_verifikasi"]

            pilihan_status = [
                "Belum Diverifikasi",
                "Terverifikasi",
                "Perlu Perbaikan"
            ]

            if status_lama not in pilihan_status:
                status_lama = "Belum Diverifikasi"

            status_baru = st.selectbox(
                "Status Verifikasi",
                pilihan_status,
                index=pilihan_status.index(status_lama)
            )

            catatan_lama = detail.iloc[0]["catatan_operator"]

            catatan = st.text_area(
                "Catatan Operator",
                value="" if pd.isna(catatan_lama) else str(catatan_lama)
            )

            if st.button("Simpan Hasil Verifikasi"):
                conn.execute(
                    """UPDATE calon_pendaftar
                       SET status_verifikasi = ?,
                           catatan_operator = ?,
                           updated_at = CURRENT_TIMESTAMP
                       WHERE no_pendaftaran = ?""",
                    (status_baru, catatan, pilihan)
                )

                conn.commit()
                conn.close()

                st.success("Hasil verifikasi berhasil disimpan!")
                st.rerun()
        else:
            st.info("Tidak ada data pendaftar yang ditemukan.")

        if conn:
            conn.close()


elif menu == "Portal Admin":

    if (
        st.session_state.user_login is None
        or st.session_state.user_login["role"] != "admin"
    ):
        st.error("Akses ditolak! Halaman ini khusus Administrator.")
        st.stop()

    st.title("🛡️ Portal Administrator")
    st.write(
        "Dashboard pengelolaan dan pemantauan "
        "Sistem Pendukung Keputusan FDSS KIP Kuliah."
    )

    if not os.path.exists(OPERATIONAL_DB_PATH):
        st.error("Database operasional belum tersedia.")

    else:
        conn = get_operational_connection()

        # =====================================
        # 1. STATISTIK SISTEM
        # =====================================

        st.subheader("Ringkasan Sistem")

        total_user = pd.read_sql_query(
            "SELECT COUNT(*) AS jumlah FROM users",
            conn
        ).iloc[0]["jumlah"]

        total_pendaftar = pd.read_sql_query(
            "SELECT COUNT(*) AS jumlah FROM calon_pendaftar",
            conn
        ).iloc[0]["jumlah"]

        total_evaluasi = pd.read_sql_query(
            "SELECT COUNT(*) AS jumlah FROM hasil_evaluasi_fdss",
            conn
        ).iloc[0]["jumlah"]

        total_penerima = pd.read_sql_query(
            "SELECT COUNT(*) AS jumlah FROM calon_penerima",
            conn
        ).iloc[0]["jumlah"]

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Total Pengguna", total_user)
        col2.metric("Total Pendaftar", total_pendaftar)
        col3.metric("Total Evaluasi", total_evaluasi)
        col4.metric("Calon Penerima", total_penerima)

        st.divider()

        # =====================================
        # 2. MANAJEMEN PENGGUNA
        # =====================================

        st.subheader("Manajemen Pengguna")

        pengguna = pd.read_sql_query(
            """
            SELECT
                user_id,
                username,
                nama_lengkap,
                role,
                no_pendaftaran,
                created_at
            FROM users
            ORDER BY user_id
            """,
            conn
        )

        st.dataframe(
            pengguna,
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        # =====================================
        # 3. HASIL EVALUASI FDSS
        # =====================================

        st.subheader("Hasil Evaluasi FDSS")

        evaluasi = pd.read_sql_query(
            """
            SELECT
                no_pendaftaran,
                skor_pakar,
                indeks_fuzzy,
                kategori_keputusan,
                flag_gugur,
                evaluated_at
            FROM hasil_evaluasi_fdss
            ORDER BY indeks_fuzzy DESC
            """,
            conn
        )

        st.dataframe(
            evaluasi,
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        # =====================================
        # 4. DAFTAR CALON PENERIMA
        # =====================================

        st.subheader("Rekomendasi Calon Penerima")

        penerima = pd.read_sql_query(
            """
            SELECT
                no_pendaftaran,
                nama_siswa,
                prodi,
                indeks_fuzzy,
                peringkat_prodi,
                status_rekomendasi
            FROM calon_penerima
            ORDER BY indeks_fuzzy DESC
            """,
            conn
        )

        st.dataframe(
            penerima,
            use_container_width=True,
            hide_index=True
        )

               # =====================================
        # EKSPOR DAFTAR NOMINASI CALON PENERIMA
        # =====================================

        st.subheader("📥 Ekspor Daftar Nominasi")

        data_ekspor = penerima.copy()

        # Unduh Excel
        buffer_excel = BytesIO()

        data_ekspor.to_excel(
            buffer_excel,
            index=False,
            engine="openpyxl"
        )

        st.download_button(
            label="📊 Download Excel",
            data=buffer_excel.getvalue(),
            file_name="Daftar_Nominasi_KIP_Kuliah.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

        # Unduh CSV
        file_csv = data_ekspor.to_csv(
            index=False
        ).encode("utf-8-sig")

        st.download_button(
            label="📄 Download CSV",
            data=file_csv,
            file_name="Daftar_Nominasi_KIP_Kuliah.csv",
            mime="text/csv"
        )

        st.divider()
        st.divider()

        # =====================================
        # 5. PENETAPAN FINAL CALON PENERIMA
        # =====================================

        st.subheader("Penetapan Final Calon Penerima")

        st.write(
            "Admin dapat menetapkan atau menolak calon penerima "
            "berdasarkan hasil rekomendasi sistem FDSS."
        )

        # Mengambil calon penerima yang belum memiliki
        # catatan penetapan final
        kandidat = pd.read_sql_query(
            """
            SELECT
                cp.no_pendaftaran,
                cp.nama_siswa,
                cp.prodi,
                cp.indeks_fuzzy,
                cp.peringkat_prodi
            FROM calon_penerima cp
            LEFT JOIN penetapan_final pf
                ON cp.no_pendaftaran = pf.no_pendaftaran
            WHERE pf.no_pendaftaran IS NULL
            ORDER BY cp.indeks_fuzzy DESC
            """,
            conn
        )

        if kandidat.empty:
            st.info(
                "Semua calon penerima rekomendasi sudah memiliki "
                "catatan penetapan final."
            )

        else:
            st.write("### Pilih Calon Penerima")

            pilihan = st.selectbox(
                "Nomor Pendaftaran",
                kandidat["no_pendaftaran"].tolist()
            )

            calon = kandidat[
                kandidat["no_pendaftaran"] == pilihan
            ].iloc[0]

            st.write("### Informasi Calon Penerima")

            col1, col2 = st.columns(2)

            col1.write("**Nama:** " + str(calon["nama_siswa"]))
            col1.write("**Program Studi:** " + str(calon["prodi"]))

            col2.write(
                "**Indeks Fuzzy:** "
                + str(calon["indeks_fuzzy"])
            )

            col2.write(
                "**Peringkat Prodi:** "
                + str(calon["peringkat_prodi"])
            )

            st.divider()

            st.write("### Formulir Penetapan")

            nomor_sk = st.text_input(
                "Nomor Surat Keputusan (SK)",
                placeholder="Masukkan nomor SK"
            )

            admin = st.text_input(
                "Nama Admin yang Menetapkan",
                placeholder="Masukkan nama admin"
            )

            status = st.selectbox(
                "Keputusan Penetapan",
                ["Ditetapkan", "Ditolak"]
            )

            if st.button("Simpan Penetapan Final"):

                if not nomor_sk.strip():
                    st.warning("Nomor SK wajib diisi.")

                elif not admin.strip():
                    st.warning("Nama admin wajib diisi.")

                else:
                    try:
                        conn.execute(
                            """
                            INSERT INTO penetapan_final (
                                nomor_sk,
                                no_pendaftaran,
                                nama_siswa,
                                asal_sekolah,
                                prodi,
                                indeks_fuzzy,
                                status_penetapan,
                                ditetapkan_oleh,
                                tanggal_penetapan
                            )
                            SELECT
                                ?,
                                cp.no_pendaftaran,
                                cp.nama_siswa,
                                cp.asal_sekolah,
                                cp.prodi,
                                cp.indeks_fuzzy,
                                ?,
                                ?,
                                CURRENT_TIMESTAMP
                            FROM calon_pendaftar cp
                            WHERE cp.no_pendaftaran = ?
                            """,
                            (
                                nomor_sk.strip(),
                                status,
                                admin.strip(),
                                pilihan
                            )
                        )

                        if conn.total_changes == 0:
                            raise ValueError(
                                "Data pendaftar tidak ditemukan."
                            )

                        conn.commit()

                        st.success(
                            "Penetapan final berhasil disimpan!"
                        )
                        st.rerun()

                    except sqlite3.IntegrityError:
                        conn.rollback()
                        st.error(
                            "Data penetapan sudah tersedia atau "
                            "nomor SK tidak dapat digunakan."
                        )

                    except Exception as e:
                        conn.rollback()
                        st.error(
                            f"Gagal menyimpan penetapan: {e}"
                        )

        st.divider()

        # =====================================
        # 6. RIWAYAT PENETAPAN FINAL
        # =====================================

        st.subheader("Riwayat Penetapan Final")

        penetapan = pd.read_sql_query(
            """
            SELECT
                nomor_sk,
                no_pendaftaran,
                nama_siswa,
                prodi,
                indeks_fuzzy,
                status_penetapan,
                ditetapkan_oleh,
                tanggal_penetapan
            FROM penetapan_final
            ORDER BY tanggal_penetapan DESC
            """,
            conn
        )

        if penetapan.empty:
            st.info(
                "Belum ada riwayat penetapan final."
            )
        else:
            st.dataframe(
                penetapan,
                use_container_width=True,
                hide_index=True
            )

        
        # =====================================
        # 7. BATCH RE-EVALUATION FDSS
        # =====================================

        st.divider()
        st.subheader("🔄 Evaluasi Ulang Seluruh Data")

        st.write(
            "Administrator dapat menjalankan evaluasi ulang "
            "seluruh pendaftar menggunakan konfigurasi bobot "
            "FDSS terbaru."
        )

        if st.button("Jalankan Evaluasi Ulang Seluruh Data"):

            try:
                # Membaca konfigurasi FDSS
                config_path = os.path.join(
                    BASE_DIR,
                    "rules_config.json"
                )

                cfg_batch = load_rules(config_path)

                # Mengambil seluruh data pendaftar
                data_batch = pd.read_sql_query(
                    "SELECT * FROM calon_pendaftar",
                    conn
                )

                if data_batch.empty:
                    st.warning(
                        "Belum ada data pendaftar untuk dievaluasi."
                    )

                else:
                    # Menyesuaikan nama kolom database
                    # dengan format yang dibutuhkan FDSS Engine
                    data_batch = data_batch.rename(columns={
                        "aktif_dtsen": "Aktif DTSEN",
                        "desil_dtsen": "Desil DTSEN",
                        "no_kip": "No. KIP",
                        "no_kks": "No. KKS",
                        "pekerjaan_ayah": "Pekerjaan Ayah",
                        "pekerjaan_ibu": "Pekerjaan Ibu",
                        "penghasilan_ayah": "Penghasilan Ayah",
                        "penghasilan_ibu": "Penghasilan Ibu",
                        "kepemilikan_rumah": "Kepemilikan Rumah",
                        "sumber_listrik": "Sumber Listrik",
                        "luas_tanah": "Luas Tanah",
                        "luas_bangunan": "Luas Bangunan",
                        "sumber_air": "Sumber Air",
                        "mck": "MCK",
                        "prestasi_siswa": "Prestasi Siswa",
                        "jumlah_tanggungan": "Jumlah Tanggungan",
                        "jarak_pusat_kota_km": "Jarak Pusat Kota (KM)"
                    })

                    jumlah_berhasil = 0

                    # Memulai transaksi database
                    for _, baris in data_batch.iterrows():

                        hasil = evaluate_applicant(
                            baris,
                            cfg_batch
                        )

                        cursor = conn.execute(
                            """
                            UPDATE hasil_evaluasi_fdss
                            SET
                                skor_pakar = ?,
                                indeks_fuzzy = ?,
                                kategori_keputusan = ?,
                                flag_gugur = ?,
                                evaluated_at = CURRENT_TIMESTAMP
                            WHERE no_pendaftaran = ?
                            """,
                            (
                                hasil["Skor_Pakar"],
                                hasil["Indeks_Fuzzy"],
                                hasil["Kategori_Keputusan"],
                                int(bool(hasil["Flag_Gugur"])),
                                baris["no_pendaftaran"]
                            )
                        )

                        if cursor.rowcount > 0:
                            jumlah_berhasil += 1
                        
                         # Pastikan seluruh evaluasi berhasil
                    if jumlah_berhasil != len(data_batch):
                        raise ValueError(
                            "Sinkronisasi dibatalkan karena "
                            "tidak semua evaluasi berhasil diperbarui."
                        )

                    # ==========================================
                    # SINKRONISASI REKOMENDASI CALON PENERIMA
                    # ==========================================

                    # Mengambil 16 kandidat terbaik yang tidak gugur
                    data_rekomendasi = pd.read_sql_query(
                        """
                        SELECT
                            p.no_pendaftaran,
                            p.nama_siswa,
                            p.prodi,
                            h.indeks_fuzzy
                        FROM hasil_evaluasi_fdss h
                        INNER JOIN calon_pendaftar p
                            ON h.no_pendaftaran = p.no_pendaftaran
                        WHERE COALESCE(h.flag_gugur, 1) = 0
                        ORDER BY
                            h.indeks_fuzzy DESC,
                            p.no_pendaftaran ASC
                        LIMIT 16
                        """,
                        conn
                    )

                    if data_rekomendasi.empty:
                        raise ValueError(
                            "Tidak ada kandidat yang memenuhi syarat "
                            "untuk dijadikan rekomendasi."
                        )

                    # Memasukkan atau memperbarui 16 rekomendasi
                    for peringkat, (_, kandidat) in enumerate(
                        data_rekomendasi.iterrows(),
                        start=1
                    ):
                        conn.execute(
                            """
                            INSERT INTO calon_penerima (
                                no_pendaftaran,
                                nama_siswa,
                                prodi,
                                indeks_fuzzy,
                                peringkat_prodi,
                                tanggal_nominasi,
                                status_rekomendasi
                            )
                            VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP, ?)

                            ON CONFLICT(no_pendaftaran)
                            DO UPDATE SET
                                nama_siswa = excluded.nama_siswa,
                                prodi = excluded.prodi,
                                indeks_fuzzy = excluded.indeks_fuzzy,
                                peringkat_prodi = excluded.peringkat_prodi
                            """,
                            (
                                kandidat["no_pendaftaran"],
                                kandidat["nama_siswa"],
                                kandidat["prodi"],
                                float(kandidat["indeks_fuzzy"]),
                                peringkat,
                                "Direkomendasikan"
                            )
                        )

                    # Menghapus nominasi lama yang tidak lagi masuk
                    # 16 besar, kecuali kandidat yang sudah memiliki SK.
                    daftar_nomor = data_rekomendasi[
                        "no_pendaftaran"
                    ].tolist()

                    placeholder = ",".join(
                        ["?"] * len(daftar_nomor)
                    )

                    conn.execute(
                        f"""
                        DELETE FROM calon_penerima
                        WHERE no_pendaftaran NOT IN ({placeholder})
                        AND NOT EXISTS (
                            SELECT 1
                            FROM penetapan_final pf
                            WHERE pf.no_pendaftaran =
                                  calon_penerima.no_pendaftaran
                        )
                        """,
                        daftar_nomor
                    )

                    # Simpan evaluasi dan rekomendasi bersama-sama
                    conn.commit()

                    st.success(
                        f"Evaluasi ulang selesai! "
                        f"{jumlah_berhasil} dari {len(data_batch)} "
                        f"data berhasil diperbarui."
                    )

                    st.success(
                        f"Sinkronisasi rekomendasi berhasil! "
                        f"{len(data_rekomendasi)} kandidat terbaik "
                        f"telah diperbarui."
                    )

            except Exception as e:
                conn.rollback()
                st.error(f"Evaluasi ulang gagal: {e}")

        # =====================================
        # 7. WHAT-IF ANALYSIS FDSS
        # =====================================

        st.divider()
        st.subheader("🔬 What-If Analysis FDSS")

        st.write(
            "Simulasi perubahan bobot untuk melihat dampaknya "
            "terhadap hasil dan peringkat calon penerima. "
            "Simulasi ini tidak mengubah hasil resmi."
        )

        try:
            # Membaca konfigurasi resmi
            config_path = os.path.join(
                BASE_DIR,
                "rules_config.json"
            )

            cfg_resmi = load_rules(config_path)
            cfg_simulasi = copy.deepcopy(cfg_resmi)

            # Mengambil data pendaftar
            data_simulasi = pd.read_sql_query(
                "SELECT * FROM calon_pendaftar",
                conn
            )

            # Menyesuaikan nama kolom database dengan FDSS Engine
            data_simulasi = data_simulasi.rename(columns={
                "aktif_dtsen": "Aktif DTSEN",
                "desil_dtsen": "Desil DTSEN",
                "no_kip": "No. KIP",
                "no_kks": "No. KKS",
                "pekerjaan_ayah": "Pekerjaan Ayah",
                "pekerjaan_ibu": "Pekerjaan Ibu",
                "penghasilan_ayah": "Penghasilan Ayah",
                "penghasilan_ibu": "Penghasilan Ibu",
                "kepemilikan_rumah": "Kepemilikan Rumah",
                "sumber_listrik": "Sumber Listrik",
                "luas_tanah": "Luas Tanah",
                "luas_bangunan": "Luas Bangunan",
                "sumber_air": "Sumber Air",
                "mck": "MCK",
                "prestasi_siswa": "Prestasi Siswa",
                "jumlah_tanggungan": "Jumlah Tanggungan",
                "jarak_pusat_kota_km": "Jarak Pusat Kota (KM)"
            })

            if data_simulasi.empty:
                st.warning("Belum ada data pendaftar untuk simulasi.")

            else:
                st.markdown("### Pengaturan Bobot Simulasi")

                st.caption(
                    "Nilai 100% berarti bobot tetap sama dengan "
                    "konfigurasi resmi."
                )

                faktor_desil = st.slider(
                    "Faktor Bobot Desil",
                    min_value=50,
                    max_value=150,
                    value=100,
                    step=5,
                    key="whatif_desil"
                )

                faktor_prioritas = st.slider(
                    "Faktor Bobot Prioritas Umum",
                    min_value=50,
                    max_value=150,
                    value=100,
                    step=5,
                    key="whatif_prioritas"
                )

                faktor_jarak = st.slider(
                    "Faktor Bobot Jarak",
                    min_value=50,
                    max_value=150,
                    value=100,
                    step=5,
                    key="whatif_jarak"
                )

                # Membuat salinan bobot untuk simulasi
                for kunci in cfg_simulasi["bobot_khusus"]["desil"]:
                    cfg_simulasi["bobot_khusus"]["desil"][kunci] = (
                        cfg_resmi["bobot_khusus"]["desil"][kunci]
                        * faktor_desil / 100
                    )

                for kunci in cfg_simulasi["bobot_prioritas_umum"]:
                    cfg_simulasi["bobot_prioritas_umum"][kunci] = (
                        cfg_resmi["bobot_prioritas_umum"][kunci]
                        * faktor_prioritas / 100
                    )

                for kunci in cfg_simulasi["bobot_jarak_pusat_kota"]:
                    cfg_simulasi["bobot_jarak_pusat_kota"][kunci]["bobot"] = (
                        cfg_resmi["bobot_jarak_pusat_kota"][kunci]["bobot"]
                        * faktor_jarak / 100
                    )

                # Menjalankan evaluasi simulasi
                hasil_simulasi = []

                for _, baris in data_simulasi.iterrows():
                    hasil = evaluate_applicant(
                        baris,
                        cfg_simulasi
                    )

                    hasil_simulasi.append({
                        "no_pendaftaran": baris["no_pendaftaran"],
                        "nama_siswa": baris["nama_siswa"],
                        "prodi": baris["prodi"],
                        "skor_simulasi": hasil["Skor_Pakar"],
                        "indeks_simulasi": hasil["Indeks_Fuzzy"],
                        "kategori_simulasi": hasil["Kategori_Keputusan"],
                        "gugur_simulasi": hasil["Flag_Gugur"]
                    })

                df_simulasi = pd.DataFrame(hasil_simulasi)

                # Mengambil hasil evaluasi resmi
                df_resmi = pd.read_sql_query(
                    """
                    SELECT
                        no_pendaftaran,
                        indeks_fuzzy,
                        flag_gugur
                    FROM hasil_evaluasi_fdss
                    """,
                    conn
                )

                # Membandingkan hasil resmi dan simulasi
                perbandingan = df_simulasi.merge(
                    df_resmi,
                    on="no_pendaftaran",
                    how="left"
                )

                perbandingan["indeks_fuzzy"] = pd.to_numeric(
                    perbandingan["indeks_fuzzy"],
                    errors="coerce"
                )

                perbandingan["peringkat_resmi"] = pd.NA
                perbandingan["peringkat_simulasi"] = pd.NA

                resmi_layak = perbandingan[
    pd.to_numeric(
        perbandingan["flag_gugur"],
        errors="coerce"
    ).fillna(1).eq(0)
].copy()

                resmi_layak = resmi_layak.sort_values(
                    "indeks_fuzzy",
                    ascending=False
                )

                resmi_layak["peringkat_resmi"] = range(
                    1, len(resmi_layak) + 1
                )

                simulasi_layak = perbandingan[
                    perbandingan["gugur_simulasi"] == False
                ].copy()

                simulasi_layak = simulasi_layak.sort_values(
                    "indeks_simulasi",
                    ascending=False
                )

                simulasi_layak["peringkat_simulasi"] = range(
                    1, len(simulasi_layak) + 1
                )

                perbandingan = perbandingan.drop(
                    columns=["peringkat_resmi", "peringkat_simulasi"]
                ).merge(
                    resmi_layak[
                        ["no_pendaftaran", "peringkat_resmi"]
                    ],
                    on="no_pendaftaran",
                    how="left"
                ).merge(
                    simulasi_layak[
                        ["no_pendaftaran", "peringkat_simulasi"]
                    ],
                    on="no_pendaftaran",
                    how="left"
                )

                st.markdown("### 10 Peringkat Teratas Hasil Simulasi")

                top10 = simulasi_layak.head(10).copy()

                st.dataframe(
                    top10[
                        [
                            "no_pendaftaran",
                            "nama_siswa",
                            "prodi",
                            "skor_simulasi",
                            "indeks_simulasi",
                            "peringkat_simulasi"
                        ]
                    ],
                    use_container_width=True,
                    hide_index=True
                )

                st.markdown("### Perbandingan Peringkat")

                perbandingan["perubahan_peringkat"] = (
                    pd.to_numeric(
                        perbandingan["peringkat_resmi"],
                        errors="coerce"
                    )
                    -
                    pd.to_numeric(
                        perbandingan["peringkat_simulasi"],
                        errors="coerce"
                    )
                )

                st.dataframe(
                    perbandingan[
                        [
                            "no_pendaftaran",
                            "nama_siswa",
                            "peringkat_resmi",
                            "peringkat_simulasi",
                            "perubahan_peringkat"
                        ]
                    ].sort_values(
                        "peringkat_simulasi",
                        na_position="last"
                    ),
                    use_container_width=True,
                    hide_index=True
                )
                
                # =====================================
                # 8. PERBANDINGAN TIGA SKENARIO
                # =====================================

                st.divider()
                st.subheader("📊 Perbandingan Tiga Skenario Sensitivitas")

                st.write(
                    "Ketiga skenario berikut menggunakan data pendaftar "
                    "yang sama dengan konfigurasi bobot resmi sebagai "
                    "dasar simulasi."
                )

                daftar_skenario = {
                    "Skenario A - Desil 150%": {
                        "desil": 150,
                        "prioritas": 100,
                        "jarak": 100
                    },
                    "Skenario B - Prioritas 150%": {
                        "desil": 100,
                        "prioritas": 150,
                        "jarak": 100
                    },
                    "Skenario C - Jarak 150%": {
                        "desil": 100,
                        "prioritas": 100,
                        "jarak": 150
                    }
                }

                seluruh_hasil_skenario = []

                for nama_skenario, faktor in daftar_skenario.items():

                    cfg_skenario = copy.deepcopy(cfg_resmi)

                    # Mengubah bobot Desil
                    for kunci in cfg_skenario["bobot_khusus"]["desil"]:
                        cfg_skenario["bobot_khusus"]["desil"][kunci] = (
                            cfg_resmi["bobot_khusus"]["desil"][kunci]
                            * faktor["desil"] / 100
                        )

                    # Mengubah bobot Prioritas Umum
                    for kunci in cfg_skenario["bobot_prioritas_umum"]:
                        cfg_skenario["bobot_prioritas_umum"][kunci] = (
                            cfg_resmi["bobot_prioritas_umum"][kunci]
                            * faktor["prioritas"] / 100
                        )

                    # Mengubah bobot Jarak
                    for kunci in cfg_skenario["bobot_jarak_pusat_kota"]:
                        cfg_skenario["bobot_jarak_pusat_kota"][kunci]["bobot"] = (
                            cfg_resmi["bobot_jarak_pusat_kota"][kunci]["bobot"]
                            * faktor["jarak"] / 100
                        )

                    hasil_skenario = []

                    for _, baris in data_simulasi.iterrows():

                        hasil = evaluate_applicant(
                            baris,
                            cfg_skenario
                        )

                        if not hasil["Flag_Gugur"]:

                            hasil_skenario.append({
                                "Skenario": nama_skenario,
                                "no_pendaftaran": baris["no_pendaftaran"],
                                "nama_siswa": baris["nama_siswa"],
                                "prodi": baris["prodi"],
                                "skor": hasil["Skor_Pakar"],
                                "indeks_fuzzy": hasil["Indeks_Fuzzy"]
                            })

                    df_skenario = pd.DataFrame(hasil_skenario)

                    if not df_skenario.empty:

                        df_skenario = df_skenario.sort_values(
                            "indeks_fuzzy",
                            ascending=False
                        ).reset_index(drop=True)

                        df_skenario["peringkat"] = (
                            range(1, len(df_skenario) + 1)
                        )

                        seluruh_hasil_skenario.append(df_skenario)

                # Menggabungkan hasil ketiga skenario
                if seluruh_hasil_skenario:

                    hasil_gabungan = pd.concat(
                        seluruh_hasil_skenario,
                        ignore_index=True
                    )

                    st.markdown("### 10 Kandidat Teratas Setiap Skenario")

                    tab_a, tab_b, tab_c = st.tabs([
                        "Skenario A",
                        "Skenario B",
                        "Skenario C"
                    ])

                    for tab, nama_skenario in zip(
                        [tab_a, tab_b, tab_c],
                        daftar_skenario.keys()
                    ):

                        with tab:

                            tabel = hasil_gabungan[
                                hasil_gabungan["Skenario"] == nama_skenario
                            ]

                            st.dataframe(
                                tabel[
                                    [
                                        "no_pendaftaran",
                                        "nama_siswa",
                                        "prodi",
                                        "skor",
                                        "indeks_fuzzy",
                                        "peringkat"
                                    ]
                                ],
                                use_container_width=True,
                                hide_index=True
                            )

                    st.markdown("### Ringkasan Jumlah Kandidat")

                    ringkasan_skenario = (
                        hasil_gabungan.groupby("Skenario")
                        .agg(
                            Jumlah_Kandidat=("no_pendaftaran", "count"),
                            Rata_Rata_Indeks=("indeks_fuzzy", "mean")
                        )
                        .reset_index()
                    )

                    st.dataframe(
                        ringkasan_skenario,
                        use_container_width=True,
                        hide_index=True
                    )

                
                    # =====================================
                    # 9. KORELASI PERINGKAT SPEARMAN
                    # =====================================

                    st.divider()
                    st.subheader("📈 Analisis Korelasi Spearman")

                    st.write(
                        "Mengukur hubungan antara peringkat resmi "
                        "FDSS dengan peringkat dari masing-masing "
                        "skenario perubahan bobot."
                    )

                    # Menggabungkan seluruh peringkat skenario
                    peringkat_semua = hasil_gabungan.pivot(
                        index="no_pendaftaran",
                        columns="Skenario",
                        values="peringkat"
                    ).reset_index()

                    # Mengambil peringkat resmi
                    peringkat_resmi_spearman = perbandingan[
                        [
                            "no_pendaftaran",
                            "peringkat_resmi"
                        ]
                    ].copy()

                    # Menggabungkan peringkat resmi dan simulasi
                    data_spearman = peringkat_resmi_spearman.merge(
                        peringkat_semua,
                        on="no_pendaftaran",
                        how="inner"
                    )

                    kolom_skenario = list(daftar_skenario.keys())

                    hasil_spearman = []

                    for nama_skenario in kolom_skenario:

                        pasangan = data_spearman[
                            [
                                "peringkat_resmi",
                                nama_skenario
                            ]
                        ].dropna()

                        # Spearman dihitung dari korelasi
                        # antara kedua kelompok peringkat
                        korelasi = (
                            pasangan["peringkat_resmi"]
                            .rank()
                            .corr(
                                pasangan[nama_skenario].rank(),
                                method="pearson"
                            )
                        )

                        hasil_spearman.append({
                            "Skenario": nama_skenario,
                            "Jumlah Kandidat": len(pasangan),
                            "Korelasi Spearman": korelasi
                        })

                    df_spearman = pd.DataFrame(hasil_spearman)

                    st.dataframe(
                        df_spearman,
                        use_container_width=True,
                        hide_index=True
                    )

                    st.caption(
                        "Nilai mendekati +1 menunjukkan urutan "
                        "peringkat semakin konsisten dengan hasil resmi."
                    )

                    # =====================================
                    # 10. GRAFIK PERGESERAN PERINGKAT
                    # =====================================

                    st.divider()
                    st.subheader("📊 Grafik Pergeseran Peringkat")

                    st.write(
                        "Grafik menunjukkan perubahan posisi kandidat "
                        "dibandingkan dengan peringkat resmi FDSS."
                    )

                    # Menggabungkan nama kandidat
                    data_pergeseran = data_spearman.merge(
                        perbandingan[
                            ["no_pendaftaran", "nama_siswa"]
                        ].drop_duplicates(
                            subset=["no_pendaftaran"]
                        ),
                        on="no_pendaftaran",
                        how="left"
                    )

                    daftar_pergeseran = []

                    for nama_skenario in kolom_skenario:

                        sementara = data_pergeseran[
                            [
                                "no_pendaftaran",
                                "nama_siswa",
                                "peringkat_resmi",
                                nama_skenario
                            ]
                        ].dropna().copy()

                        sementara["perubahan_peringkat"] = (
                            sementara[nama_skenario]
                            - sementara["peringkat_resmi"]
                        )

                        sementara["Skenario"] = nama_skenario

                        daftar_pergeseran.append(sementara)

                    df_pergeseran = pd.concat(
                        daftar_pergeseran,
                        ignore_index=True
                    )

                    # Mengambil 10 perubahan terbesar
                    df_grafik = (
                        df_pergeseran
                        .assign(
                            besar_perubahan=lambda x:
                            x["perubahan_peringkat"].abs()
                        )
                        .sort_values(
                            "besar_perubahan",
                            ascending=False
                        )
                        .groupby("Skenario")
                        .head(10)
                    )

                    # Membuat grafik
                    grafik_pergeseran = px.bar(
                        df_grafik,
                        x="perubahan_peringkat",
                        y="nama_siswa",
                        color="Skenario",
                        orientation="h",
                        facet_col="Skenario",
                        facet_col_wrap=1,
                        title="10 Pergeseran Peringkat Terbesar per Skenario",
                        labels={
                            "perubahan_peringkat": "Perubahan Peringkat",
                            "nama_siswa": "Nama Kandidat",
                            "Skenario": "Skenario"
                        },
                        height=900
                    )

                    grafik_pergeseran.update_layout(
                        showlegend=False
                    )

                    st.plotly_chart(
                        grafik_pergeseran,
                        use_container_width=True
                    )

                    st.caption(
                        "Nilai negatif berarti peringkat kandidat membaik "
                        "(nomor peringkat semakin kecil). "
                        "Nilai positif berarti peringkat menurun."
                    )

                
                    # =====================================
                    # 11. PERBANDINGAN FDSS VS SAW
                    # =====================================

                    st.divider()
                    st.subheader("⚖️ Perbandingan Metode FDSS vs SAW")

                    st.write(
                        "Metode SAW menggunakan empat dimensi penilaian "
                        "dengan bobot sama rata sebesar 25% per dimensi."
                    )

                    hasil_saw = []

                    for _, baris in data_simulasi.iterrows():

                        hasil_fdss = evaluate_applicant(
                            baris,
                            cfg_resmi
                        )

                        # Kandidat yang gugur tidak diranking
                        if hasil_fdss["Flag_Gugur"]:
                            continue

                        detail = hasil_fdss["Detail_Poin"]

                        c1 = detail["C1 Administrasi & DTSEN"]
                        c2 = detail["C2 Ekonomi Orang Tua"]
                        c3 = detail["C3 Rumah & Sanitasi"]
                        c4 = detail["C4 Kondisi Pendukung"]

                        # Perhitungan SAW berbobot sama rata
                        nilai_saw = (
                            (c1 * 0.25)
                            + (c2 * 0.25)
                            + (c3 * 0.25)
                            + (c4 * 0.25)
                        )

                        hasil_saw.append({
                            "no_pendaftaran": baris["no_pendaftaran"],
                            "nama_siswa": baris["nama_siswa"],
                            "prodi": baris["prodi"],
                            "nilai_saw": round(nilai_saw, 4),
                            "indeks_fdss": hasil_fdss["Indeks_Fuzzy"]
                        })

                    df_perbandingan_metode = pd.DataFrame(hasil_saw)

                    if not df_perbandingan_metode.empty:

                        # Peringkat SAW
                        df_perbandingan_metode = (
                            df_perbandingan_metode.sort_values(
                                "nilai_saw",
                                ascending=False
                            ).reset_index(drop=True)
                        )

                        df_perbandingan_metode["peringkat_saw"] = (
                            range(
                                1,
                                len(df_perbandingan_metode) + 1
                            )
                        )

                        # Peringkat FDSS
                        df_perbandingan_metode = (
                            df_perbandingan_metode.sort_values(
                                "indeks_fdss",
                                ascending=False
                            ).reset_index(drop=True)
                        )

                        df_perbandingan_metode["peringkat_fdss"] = (
                            range(
                                1,
                                len(df_perbandingan_metode) + 1
                            )
                        )

                        # Menghitung perubahan peringkat
                        df_perbandingan_metode[
                            "selisih_peringkat"
                        ] = (
                            df_perbandingan_metode["peringkat_saw"]
                            - df_perbandingan_metode["peringkat_fdss"]
                        )

                        st.markdown("### Tabel Perbandingan Peringkat")

                        st.dataframe(
                            df_perbandingan_metode[
                                [
                                    "no_pendaftaran",
                                    "nama_siswa",
                                    "nilai_saw",
                                    "indeks_fdss",
                                    "peringkat_saw",
                                    "peringkat_fdss",
                                    "selisih_peringkat"
                                ]
                            ],
                            use_container_width=True,
                            hide_index=True
                        )

                        st.markdown("### 10 Kandidat Teratas SAW")

                        st.dataframe(
                            df_perbandingan_metode.head(10)[
                                [
                                    "no_pendaftaran",
                                    "nama_siswa",
                                    "prodi",
                                    "nilai_saw",
                                    "peringkat_saw"
                                ]
                            ],
                            use_container_width=True,
                            hide_index=True
                        )

                        # =====================================
                        # 12. CONTOH RANK REVERSAL
                        # =====================================

                        st.divider()
                        st.subheader("🔄 Contoh Rank Reversal")

                        pasangan_reversal = []

                        for i in range(len(df_perbandingan_metode)):
                            for j in range(i + 1, len(df_perbandingan_metode)):

                                a = df_perbandingan_metode.iloc[i]
                                b = df_perbandingan_metode.iloc[j]

                                if (
                                    (a["peringkat_fdss"] < b["peringkat_fdss"]
                                     and a["peringkat_saw"] > b["peringkat_saw"])
                                    or
                                    (a["peringkat_fdss"] > b["peringkat_fdss"]
                                     and a["peringkat_saw"] < b["peringkat_saw"])
                                ):
                                    pasangan_reversal.append({
                                        "Kandidat A": a["nama_siswa"],
                                        "Peringkat FDSS A": a["peringkat_fdss"],
                                        "Peringkat SAW A": a["peringkat_saw"],
                                        "Kandidat B": b["nama_siswa"],
                                        "Peringkat FDSS B": b["peringkat_fdss"],
                                        "Peringkat SAW B": b["peringkat_saw"]
                                    })

                        if pasangan_reversal:
                            st.write(
                                "Ditemukan pasangan kandidat dengan "
                                "urutan berbeda antara FDSS dan SAW."
                            )

                            st.dataframe(
                                pd.DataFrame(pasangan_reversal).head(2),
                                use_container_width=True,
                                hide_index=True
                            )
                        else:
                            st.info(
                                "Tidak ditemukan pasangan kandidat "
                                "dengan urutan berbeda antara FDSS dan SAW."
                            )

                    else:
                        st.warning(
                            "Tidak ada kandidat memenuhi syarat "
                            "untuk dibandingkan menggunakan SAW."
                        )

                else:
                    st.warning(
                        "Belum ada hasil kandidat yang dapat dibandingkan."
                    )

        except Exception as e:
            st.error(
                f"Terjadi kesalahan pada What-If Analysis: {e}"
            )
        # =====================================
        # 13. EXECUTIVE SUMMARY
        # =====================================

        st.divider()
        st.subheader("📑 Executive Summary")

        st.markdown("""
## Sistem Pendukung Keputusan Penerimaan KIP Kuliah Menggunakan Metode FDSS

Sistem Pendukung Keputusan Penerimaan KIP Kuliah menggunakan metode Fuzzy Decision Support System (FDSS) dikembangkan untuk membantu proses evaluasi dan penentuan calon penerima bantuan pendidikan di Universitas Lembah Dempo. Sistem ini menerapkan metode Fuzzy Inference System Mamdani dengan proses defuzzifikasi centroid untuk menghasilkan penilaian berdasarkan beberapa dimensi, yaitu administrasi dan DTSEN, kondisi ekonomi orang tua, kondisi rumah dan sanitasi, serta kondisi pendukung lainnya. Berdasarkan simulasi terhadap 80 data pendaftar, diperoleh 64 kandidat yang memenuhi persyaratan untuk mengikuti pemeringkatan dan 16 kandidat yang gugur secara administratif.

Analisis sensitivitas dilakukan melalui tiga skenario perubahan bobot, yaitu peningkatan bobot Desil, Prioritas, dan Jarak secara bergantian. Pengujian ini bertujuan untuk mengetahui bagaimana perubahan bobot kriteria dapat memengaruhi hasil evaluasi dan urutan peringkat calon penerima. Hasil dari setiap skenario dibandingkan dengan hasil peringkat resmi FDSS menggunakan korelasi Spearman dan visualisasi pergeseran peringkat. Analisis tersebut dapat menjadi bahan evaluasi terhadap kestabilan hasil keputusan ketika terdapat perubahan prioritas penilaian.

Selain analisis sensitivitas, dilakukan perbandingan antara metode FDSS dan Simple Additive Weighting (SAW). Dalam pengujian ini, SAW menggunakan empat dimensi penilaian dengan bobot yang sama, yaitu masing-masing sebesar 25%. Perbandingan menghasilkan perbedaan urutan peringkat pada sejumlah pasangan kandidat, yang ditunjukkan melalui dua contoh Rank Reversal. Temuan ini memperlihatkan bahwa pendekatan agregasi yang berbeda dapat menghasilkan urutan prioritas kandidat yang berbeda pula. Perbandingan tersebut menggunakan nilai empat dimensi yang dihasilkan dari evaluasi FDSS sebagai dasar perhitungan SAW.

Berdasarkan hasil pengujian, sistem FDSS dapat digunakan sebagai alat bantu untuk mendukung proses evaluasi, pemeringkatan, dan transparansi seleksi calon penerima KIP Kuliah. Pihak universitas disarankan menggunakan hasil sistem sebagai bahan pertimbangan dalam pengambilan keputusan, dengan tetap melakukan verifikasi dokumen dan pemeriksaan administratif terhadap setiap calon penerima. Penetapan akhir hendaknya tetap dilakukan oleh pihak berwenang sesuai ketentuan program KIP Kuliah yang berlaku, sehingga keputusan yang dihasilkan dapat dipertanggungjawabkan secara objektif dan transparan.
        """)

        conn.close()
