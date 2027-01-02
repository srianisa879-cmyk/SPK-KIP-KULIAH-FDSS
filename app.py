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
# TEMA VISUAL — ELEGANT LAVENDER ACADEMIC
# ==========================================
st.markdown("""
<style>
:root {
  --navy: #202B50;
  --navy-deep: #17213D;
  --lavender: #B9A0D9;
  --purple: #7654A6;
  --purple-soft: #F1EBF8;
  --gold: #D6AD55;
  --ink: #29243A;
  --muted: #716B7D;
}
.stApp { background: linear-gradient(180deg, #FBFAFD 0%, #F6F3FA 100%); color: var(--ink); }
[data-testid="stHeader"] { background: rgba(251,250,253,.88); }
.block-container { padding-top: 2rem; padding-bottom: 3rem; max-width: 1450px; }
[data-testid="stSidebar"] { background: linear-gradient(180deg, #F0EAF7 0%, #F8F6FB 58%, #FFFFFF 100%); border-right: 1px solid #E3D9EF; }
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color: #403653; }
[data-testid="stSidebar"] hr { border-color: #DCCFEA; }
[data-testid="stSidebar"] .stButton button { background: var(--navy); color: white; border: 1px solid var(--navy); }
[data-testid="stSidebar"] .stButton button:hover { background: var(--purple); border-color: var(--purple); color: white; }
h1, h2, h3 { color: var(--navy) !important; letter-spacing: -.025em; }
h2 { padding-bottom: .35rem; border-bottom: 2px solid #E6DDF0; }
[data-testid="stMetric"] { background: #FFFFFF; border: 1px solid #E8E0F0; border-radius: 17px; padding: 18px 18px 15px; box-shadow: 0 5px 18px rgba(48,35,72,.055); }
[data-testid="stMetricLabel"] { color: #71627F !important; font-weight: 650; }
[data-testid="stMetricValue"] { color: var(--navy) !important; font-weight: 750; }
[data-testid="stMetricDelta"] { color: var(--purple) !important; }
.stButton button, .stFormSubmitButton button { border-radius: 11px; font-weight: 650; border: 1px solid #B9A0D9; transition: .18s ease; }
.stButton button[kind="primary"], .stFormSubmitButton button[kind="primary"] { background: var(--navy); color: #fff; border-color: var(--navy); }
.stButton button:hover, .stFormSubmitButton button:hover { border-color: var(--gold); color: var(--navy); box-shadow: 0 3px 12px rgba(118,84,166,.12); }
[data-baseweb="input"] > div, [data-baseweb="textarea"] > div, [data-baseweb="select"] > div { border-radius: 10px; border-color: #D9CDE6; background: #fff; }
[data-baseweb="input"]:focus-within > div, [data-baseweb="textarea"]:focus-within > div { border-color: var(--purple); box-shadow: 0 0 0 1px var(--purple); }
[data-testid="stDataFrame"] { border: 1px solid #E5DCEC; border-radius: 13px; overflow: hidden; }
[data-testid="stAlert"] { border-radius: 12px; }
[data-testid="stExpander"] { border: 1px solid #E6DDED; border-radius: 12px; background: rgba(255,255,255,.8); }
[data-testid="stTabs"] [role="tab"] { color: #675879; font-weight: 650; }
[data-testid="stTabs"] [aria-selected="true"] { color: var(--purple) !important; }
[data-testid="stTabs"] [data-baseweb="tab-highlight"] { background: var(--gold); }
hr { border-color: #E6DDED; }
.elegant-hero { background: linear-gradient(118deg, #182441 0%, #283B66 58%, #59447A 100%); color: #fff; padding: 2.25rem 2.4rem; border-radius: 23px; border-left: 7px solid var(--gold); box-shadow: 0 14px 32px rgba(32,43,80,.16); margin: .3rem 0 1.7rem; position: relative; overflow: hidden; }
.elegant-hero:after { content: '✦'; position: absolute; right: 38px; top: 18px; color: rgba(214,173,85,.28); font-size: 6rem; line-height: 1; }
.elegant-kicker { color: #E8D7A6; font-size: .78rem; letter-spacing: .13em; font-weight: 750; text-transform: uppercase; margin-bottom: .7rem; }
.elegant-hero h1 { color: #fff !important; font-size: clamp(1.8rem, 3vw, 2.65rem); line-height: 1.15; margin: 0 0 .65rem; }
.elegant-hero p { color: #E8EAF2; font-size: 1.02rem; max-width: 780px; margin: 0; line-height: 1.65; }
.elegant-section { background: #F1EBF8; border: 1px solid #E3D7EF; padding: .85rem 1.1rem; border-radius: 12px; margin: .8rem 0 1rem; color: #403653; font-weight: 700; }
.elegant-foot { color: #81788D; font-size: .82rem; text-align: center; padding: 1.4rem 0 .3rem; border-top: 1px solid #E8E0F0; margin-top: 2rem; }
@media (max-width: 700px) { .block-container { padding-left: 1rem; padding-right: 1rem; } .elegant-hero { padding: 1.5rem; } .elegant-hero:after { right: 15px; font-size: 3.5rem; } }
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
# LOGIN DAN NAVIGASI BERDASARKAN ROLE
# ==========================================


if "user_login" not in st.session_state:
    st.session_state.user_login = None

user = st.session_state.user_login

st.sidebar.markdown(
    """
    <div style="background:linear-gradient(145deg,#202B50,#59447A);padding:18px 16px;border-radius:16px;margin:8px 0 18px;border-bottom:4px solid #D6AD55;">
      <div style="font-size:1.7rem;">🎓</div>
      <div style="color:#FFFFFF;font-size:1.02rem;font-weight:800;line-height:1.35;">SPK KIP KULIAH</div>
      <div style="color:#E7DDF1;font-size:.76rem;margin-top:5px;">UNIVERSITAS LEMBAH DEMPO</div>
      <div style="color:#E8D7A6;font-size:.68rem;letter-spacing:.08em;margin-top:10px;">FDSS • DECISION SUPPORT SYSTEM</div>
    </div>
    """,
    unsafe_allow_html=True
)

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

    # ==========================================
    # HERO BANNER — TETAP MEMPERTAHANKAN DESAIN PERTAMA
    # ==========================================

    st.markdown(
        """
        <section class="elegant-hero">
          <div class="elegant-kicker">
            ✦ SISTEM INFORMASI BANTUAN PENDIDIKAN
          </div>
          <h1>SPK KIP Kuliah</h1>
          <p>
            <strong>Universitas Lembah Dempo</strong><br>
            Sistem Pendukung Keputusan penerimaan KIP Kuliah
            menggunakan metode Fuzzy Decision Support System
            (FDSS) untuk membantu evaluasi, pemeringkatan,
            dan penyajian rekomendasi secara terstruktur.
          </p>
        </section>
        """,
        unsafe_allow_html=True
    )

    # ==========================================
    # RINGKASAN SISTEM
    # ==========================================

    st.markdown(
        '<div class="elegant-section">📊 Ringkasan Sistem</div>',
        unsafe_allow_html=True
    )

    if not os.path.exists(OPERATIONAL_DB_PATH):

        st.warning("Database operasional belum tersedia.")

    else:

        conn_home = get_operational_connection()

        try:

            total = conn_home.execute(
                "SELECT COUNT(*) FROM calon_pendaftar"
            ).fetchone()[0]

            evaluasi = conn_home.execute(
                "SELECT COUNT(*) FROM hasil_evaluasi_fdss"
            ).fetchone()[0]

            penerima = conn_home.execute(
                "SELECT COUNT(*) FROM calon_penerima"
            ).fetchone()[0]

            gugur = conn_home.execute(
                """
                SELECT COUNT(*)
                FROM hasil_evaluasi_fdss
                WHERE kategori_keputusan =
                'TIDAK MEMENUHI SYARAT'
                """
            ).fetchone()[0]

            col1, col2, col3, col4 = st.columns(4)

            col1.metric("Total Pendaftar", total)
            col2.metric("Data Dievaluasi", evaluasi)
            col3.metric("Calon Penerima", penerima)
            col4.metric("Gugur Administratif", gugur)

            st.divider()

            # ==========================================
            # MENGAMBIL DATA ANALITIK
            # ==========================================

            analitik = pd.read_sql_query(
                """
                SELECT
                    p.no_pendaftaran,
                    p.prodi,
                    h.skor_pakar,
                    h.indeks_fuzzy,
                    h.kategori_keputusan,
                    h.flag_gugur
                FROM calon_pendaftar p
                INNER JOIN hasil_evaluasi_fdss h
                    ON p.no_pendaftaran = h.no_pendaftaran
                """,
                conn_home
            )

            verifikasi = pd.read_sql_query(
                """
                SELECT
                    COALESCE(
                        NULLIF(status_verifikasi, ''),
                        'Belum Diverifikasi'
                    ) AS status,
                    COUNT(*) AS jumlah
                FROM calon_pendaftar
                GROUP BY status
                """,
                conn_home
            )

        finally:
            conn_home.close()

        # ==========================================
        # MEMBERSIHKAN DATA ANALITIK
        # ==========================================

        if not analitik.empty:

            analitik["skor_pakar"] = pd.to_numeric(
                analitik["skor_pakar"],
                errors="coerce"
            )

            analitik["indeks_fuzzy"] = pd.to_numeric(
                analitik["indeks_fuzzy"],
                errors="coerce"
            )

            analitik = analitik.dropna(
                subset=["indeks_fuzzy"]
            )

            warna_keputusan = {
                "SANGAT LAYAK": "#7654A6",
                "LAYAK": "#9B82C4",
                "DIPERTIMBANGKAN": "#D6AD55",
                "KURANG LAYAK": "#C9B8DF",
                "TIDAK MEMENUHI SYARAT": "#8E536F"
            }

            # ==========================================
            # JUDUL ANALITIK
            # ==========================================

            st.markdown(
                '<div class="elegant-section">'
                '📈 Analitik Visual & Evaluasi FDSS'
                '</div>',
                unsafe_allow_html=True
            )

            st.caption(
                "Visualisasi statistik berdasarkan hasil evaluasi "
                "data pada database operasional."
            )

            # ==========================================
            # GRAFIK 1 DAN 2
            # ==========================================

            kolom1, kolom2 = st.columns(2)

            with kolom1:

                st.subheader("1. Distribusi Keputusan FDSS")

                distribusi = (
                    analitik["kategori_keputusan"]
                    .fillna("Belum Dikategorikan")
                    .value_counts()
                    .rename_axis("Kategori")
                    .reset_index(name="Jumlah")
                )

                fig1 = px.pie(
                    distribusi,
                    names="Kategori",
                    values="Jumlah",
                    hole=0.58,
                    color="Kategori",
                    color_discrete_map=warna_keputusan
                )

                fig1.update_traces(
                    textposition="inside",
                    textinfo="percent+label"
                )

                fig1.update_layout(
                    height=390,
                    margin=dict(t=25, b=20, l=10, r=10),
                    legend_title_text="Kategori Keputusan"
                )

                st.plotly_chart(
                    fig1,
                    use_container_width=True
                )

            with kolom2:

                st.subheader("2. Sebaran Pendaftar per Prodi")

                distribusi_prodi = (
                    analitik["prodi"]
                    .fillna("Tidak Diketahui")
                    .value_counts()
                    .rename_axis("Program Studi")
                    .reset_index(name="Jumlah")
                )

                fig2 = px.bar(
                    distribusi_prodi,
                    x="Program Studi",
                    y="Jumlah",
                    text="Jumlah",
                    color="Jumlah",
                    color_continuous_scale=[
                        "#E8DDF3",
                        "#B9A0D9",
                        "#7654A6",
                        "#202B50"
                    ]
                )

                fig2.update_traces(
                    textposition="outside"
                )

                fig2.update_layout(
                    height=390,
                    showlegend=False,
                    coloraxis_showscale=False,
                    margin=dict(t=25, b=20, l=10, r=10)
                )

                st.plotly_chart(
                    fig2,
                    use_container_width=True
                )

            st.divider()

            # ==========================================
            # GRAFIK 3 DAN 4
            # ==========================================

            kolom3, kolom4 = st.columns(2)

            with kolom3:

                st.subheader("3. Distribusi Indeks Kelayakan Fuzzy")

                fig3 = px.histogram(
                    analitik,
                    x="indeks_fuzzy",
                    nbins=12,
                    color_discrete_sequence=["#7654A6"]
                )

                fig3.update_layout(
                    height=370,
                    xaxis_title="Indeks Fuzzy",
                    yaxis_title="Jumlah Pendaftar",
                    margin=dict(t=25, b=20, l=10, r=10)
                )

                st.plotly_chart(
                    fig3,
                    use_container_width=True
                )

            with kolom4:

                st.subheader("4. Skor Pakar vs Indeks Fuzzy")

                data_scatter = analitik.dropna(
                    subset=["skor_pakar", "indeks_fuzzy"]
                )

                if not data_scatter.empty:

                    fig4 = px.scatter(
                        data_scatter,
                        x="skor_pakar",
                        y="indeks_fuzzy",
                        color="kategori_keputusan",
                        color_discrete_map=warna_keputusan,
                        hover_data={
                            "no_pendaftaran": False,
                            "skor_pakar": ":.0f",
                            "indeks_fuzzy": ":.4f"
                        }
                    )

                    fig4.update_layout(
                        height=370,
                        xaxis_title="Total Skor Pakar",
                        yaxis_title="Indeks Kelayakan Fuzzy",
                        margin=dict(t=25, b=20, l=10, r=10),
                        legend_title_text="Kategori"
                    )

                    st.plotly_chart(
                        fig4,
                        use_container_width=True
                    )

                else:

                    st.info(
                        "Data skor pakar belum tersedia."
                    )

            st.divider()

            # ==========================================
            # GRAFIK 5 DAN 6
            # ==========================================

            kolom5, kolom6 = st.columns(2)

            with kolom5:

                st.subheader("5. Indeks Fuzzy per Program Studi")

                data_box = analitik.dropna(
                    subset=["prodi", "indeks_fuzzy"]
                )

                fig5 = px.box(
                    data_box,
                    x="prodi",
                    y="indeks_fuzzy",
                    color="prodi",
                    color_discrete_sequence=[
                        "#7654A6",
                        "#9B82C4",
                        "#D6AD55",
                        "#B9A0D9",
                        "#59447A"
                    ]
                )

                fig5.update_layout(
                    height=370,
                    showlegend=False,
                    xaxis_title="Program Studi",
                    yaxis_title="Indeks Fuzzy",
                    margin=dict(t=25, b=20, l=10, r=10)
                )

                st.plotly_chart(
                    fig5,
                    use_container_width=True
                )

            with kolom6:

                st.subheader("6. Status Verifikasi Pendaftar")

                if not verifikasi.empty:

                    fig6 = px.bar(
                        verifikasi,
                        x="status",
                        y="jumlah",
                        text="jumlah",
                        color="status",
                        color_discrete_sequence=[
                            "#7654A6",
                            "#D6AD55",
                            "#9B82C4",
                            "#59447A"
                        ]
                    )

                    fig6.update_traces(
                        textposition="outside"
                    )

                    fig6.update_layout(
                        height=370,
                        showlegend=False,
                        xaxis_title="Status Verifikasi",
                        yaxis_title="Jumlah Pendaftar",
                        margin=dict(t=25, b=20, l=10, r=10)
                    )

                    st.plotly_chart(
                        fig6,
                        use_container_width=True
                    )

                else:

                    st.info(
                        "Data verifikasi belum tersedia."
                    )

            st.divider()

            # ==========================================
            # RINGKASAN STATISTIK AKADEMIK
            # ==========================================

            st.markdown(
                '<div class="elegant-section">'
                '📚 Ringkasan Statistik Akademik'
                '</div>',
                unsafe_allow_html=True
            )

            nilai_indeks = analitik["indeks_fuzzy"]

            stat1, stat2, stat3, stat4 = st.columns(4)

            stat1.metric(
                "Rata-rata Indeks",
                f"{nilai_indeks.mean():.4f}"
            )

            stat2.metric(
                "Indeks Tertinggi",
                f"{nilai_indeks.max():.4f}"
            )

            stat3.metric(
                "Indeks Terendah",
                f"{nilai_indeks.min():.4f}"
            )

            stat4.metric(
                "Jumlah Evaluasi",
                len(analitik)
            )

        else:

            st.info(
                "Belum tersedia data evaluasi untuk ditampilkan."
            )

    # ==========================================
    # FITUR UTAMA SISTEM
    # ==========================================

    st.divider()

    st.markdown(
        '<div class="elegant-section">🧭 Fitur Utama Sistem</div>',
        unsafe_allow_html=True
    )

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

    st.markdown(
        '<div class="elegant-foot">'
        'SPK FDSS KIP Kuliah · Universitas Lembah Dempo '
        '· Sistem Pendukung Keputusan Akademik'
        '</div>',
        unsafe_allow_html=True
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

    # 3. PENCARIAN STATUS PENDAFTARAN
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
