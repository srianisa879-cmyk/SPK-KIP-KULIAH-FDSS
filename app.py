import streamlit as st
import sqlite3
import os
import pandas as pd

# ==========================================
# KONFIGURASI APLIKASI
# ==========================================

st.set_page_config(
    page_title="SPK KIP Kuliah - Universitas Lembah Dempo",
    page_icon="🎓",
    layout="wide"
)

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

    # 1. STATISTIK PENDAFTAR
    total_pendaftar = pd.read_sql_query(
        "SELECT COUNT(*) AS total FROM calon_pendaftar",
        conn
    )["total"].iloc[0]

    total_dinilai = pd.read_sql_query(
        "SELECT COUNT(*) AS total FROM hasil_evaluasi_fdss",
        conn
    )["total"].iloc[0]

    total_nominasi = pd.read_sql_query(
        "SELECT COUNT(*) AS total FROM calon_penerima",
        conn
    )["total"].iloc[0]

    st.subheader("📊 Statistik Pendaftaran")

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Pendaftar", total_pendaftar)
    col2.metric("Sudah Dievaluasi", total_dinilai)
    col3.metric("Nominasi Penerima", total_nominasi)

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
