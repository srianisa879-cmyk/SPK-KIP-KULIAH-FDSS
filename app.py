
import streamlit as st
import sqlite3
import os

# ==========================================
# KONFIGURASI APLIKASI
# ==========================================

st.set_page_config(
    page_title="SPK KIP Kuliah - Universitas Lembah Dempo",
    page_icon="🎓",
    layout="wide"
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DB_PATH = os.path.join(
    BASE_DIR,
    "data_kip_persisten.db"
)

# ==========================================
# KONEKSI DATABASE
# ==========================================

def get_connection():
    return sqlite3.connect(DB_PATH)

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
# NAVIGASI PORTAL
# ==========================================

menu = st.sidebar.selectbox(
    "Pilih Portal",
    [
        "Beranda",
        "Portal Publik",
        "Portal Pendaftar",
        "Portal Operator",
        "Portal Admin"
    ]
)

if menu == "Beranda":

    st.header("Beranda Sistem")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Sistem", "FDSS")

    with col2:
        st.metric("Database", "SQLite")

    with col3:
        st.metric("Status", "Aktif")

    st.success("Kerangka aplikasi berhasil dijalankan.")

elif menu == "Portal Publik":

    st.header("🌐 Portal Publik")
    st.write("Portal informasi dan pencarian status pendaftaran.")

elif menu == "Portal Pendaftar":

    st.header("📝 Portal Pendaftar")
    st.write("Portal registrasi dan pembaruan data pendaftar.")

elif menu == "Portal Operator":

    st.header("🧑‍💻 Portal Operator")
    st.write("Portal verifikasi dan evaluasi data pendaftar.")

elif menu == "Portal Admin":

    st.header("⚙️ Portal Admin")
    st.write("Portal pengaturan sistem dan evaluasi FDSS.")
