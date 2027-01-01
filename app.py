import streamlit as st
import sqlite3
import os
import pandas as pd
import hashlib
import copy
from fdss_engine import evaluate_applicant, load_rules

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
            st.bar_chart(
                distribusi.set_index("kategori_keputusan")
            )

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
        total = pd.read_sql_query(
            "SELECT COUNT(*) AS jumlah FROM calon_pendaftar",
            conn
        ).iloc[0]["jumlah"]
        belum = pd.read_sql_query(
            """
            SELECT COUNT(*) AS jumlah
            FROM calon_pendaftar
            WHERE status_verifikasi IS NULL
            OR status_verifikasi = ''
            OR status_verifikasi IN (
                'Belum Diverifikasi',
                'Menunggu Verifikasi'
            )
            """,
            conn
        ).iloc[0]["jumlah"]

        sudah = pd.read_sql_query(
            """
            SELECT COUNT(*) AS jumlah
            FROM calon_pendaftar
            WHERE status_verifikasi = 'Terverifikasi'
            """,
            conn
        ).iloc[0]["jumlah"]
        perbaikan = pd.read_sql_query(
            """
            SELECT COUNT(*) AS jumlah
            FROM calon_pendaftar
            WHERE status_verifikasi = 'Perlu Perbaikan'
            """,
            conn
        ).iloc[0]["jumlah"]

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

        conn.close()
