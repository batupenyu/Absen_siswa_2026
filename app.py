import streamlit as st
import pandas as pd
import os
import json
import hashlib
from datetime import date

# ====== KONFIGURASI FILE ======
FILE_SISWA = "siswa.xlsx"
FILE_ABSENSI = "absensi.xlsx"
FILE_USERS = "users.json"

st.set_page_config(page_title="Absensi Siswa", page_icon="📋", layout="wide")


# ====== FUNGSI LOGIN ======
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


def load_users():
    if not os.path.exists(FILE_USERS):
        # Buat akun default jika belum ada file users.json
        default_users = {
            "admin": {"nama": "Administrator", "password": hash_password("admin123")}
        }
        with open(FILE_USERS, "w") as f:
            json.dump(default_users, f, indent=2)
        return default_users
    with open(FILE_USERS, "r") as f:
        return json.load(f)


def cek_login():
    if "logged_in" not in st.session_state:
        st.session_state.logged_in = False

    if not st.session_state.logged_in:
        st.title("🔐 Login Guru")
        st.caption("Masuk untuk mengakses aplikasi absensi.")

        with st.form("form_login"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submit = st.form_submit_button("Masuk", use_container_width=True)

        if submit:
            users = load_users()
            if username in users and users[username]["password"] == hash_password(password):
                st.session_state.logged_in = True
                st.session_state.username = username
                st.session_state.nama_guru = users[username]["nama"]
                st.rerun()
            else:
                st.error("Username atau password salah.")

        st.info("Akun default: **admin** / **admin123**  \nAtur/tambah akun guru lewat file `users.json`.")
        st.stop()


# ====== FUNGSI BANTU ======
def load_siswa():
    if not os.path.exists(FILE_SISWA):
        st.error(f"File '{FILE_SISWA}' tidak ditemukan. Silakan upload dulu di sidebar.")
        return pd.DataFrame(columns=["NIS", "Nama", "Kelas"])
    df = pd.read_excel(FILE_SISWA)
    df.columns = [c.strip() for c in df.columns]
    return df


def load_absensi():
    if os.path.exists(FILE_ABSENSI):
        return pd.read_excel(FILE_ABSENSI)
    return pd.DataFrame(columns=["Tanggal", "NIS", "Nama", "Kelas", "Status", "Keterangan"])


def simpan_absensi(df_baru):
    df_lama = load_absensi()
    # Hapus data lama untuk tanggal & kelas yang sama, lalu ganti dengan yang baru
    if not df_lama.empty:
        tanggal = df_baru["Tanggal"].iloc[0]
        kelas = df_baru["Kelas"].iloc[0]
        df_lama = df_lama[~((df_lama["Tanggal"] == tanggal) & (df_lama["Kelas"] == kelas))]
    df_gabung = pd.concat([df_lama, df_baru], ignore_index=True)
    df_gabung.to_excel(FILE_ABSENSI, index=False)
    return df_gabung


# ====== WAJIB LOGIN ======
cek_login()

# ====== SIDEBAR ======
st.sidebar.success(f"👤 Masuk sebagai: **{st.session_state.nama_guru}**")
if st.sidebar.button("🚪 Logout", use_container_width=True):
    st.session_state.logged_in = False
    st.rerun()

st.sidebar.markdown("---")
st.sidebar.title("⚙️ Pengaturan")

uploaded = st.sidebar.file_uploader("Upload database siswa (Excel)", type=["xlsx"])
if uploaded is not None:
    with open(FILE_SISWA, "wb") as f:
        f.write(uploaded.getbuffer())
    st.sidebar.success("Database siswa berhasil diperbarui!")

st.sidebar.markdown("---")
st.sidebar.caption(
    "Format kolom yang dibutuhkan di file siswa.xlsx:\n\n"
    "- **NIS**\n- **Nama**\n- **Kelas**"
)

menu = st.sidebar.radio("Menu", ["📝 Input Absensi", "📊 Rekap Absensi", "📅 Rekap Bulanan"])

# ====== DATA SISWA ======
df_siswa = load_siswa()

st.title("📋 Aplikasi Absensi Siswa")

# ====== MENU: INPUT ABSENSI ======
if menu == "📝 Input Absensi":
    if df_siswa.empty:
        st.warning("Data siswa belum tersedia.")
    else:
        col1, col2 = st.columns(2)
        with col1:
            tanggal = st.date_input("Tanggal Absensi", value=date.today())
        with col2:
            daftar_kelas = sorted(df_siswa["Kelas"].dropna().unique().tolist())
            kelas_pilih = st.selectbox("Pilih Kelas", daftar_kelas)

        df_kelas = df_siswa[df_siswa["Kelas"] == kelas_pilih].reset_index(drop=True)

        st.subheader(f"Daftar Siswa — Kelas {kelas_pilih}")
        st.caption("Pilih status kehadiran untuk setiap siswa lalu klik Simpan Absensi.")

        status_list = []
        keterangan_list = []

        with st.form("form_absensi"):
            for i, row in df_kelas.iterrows():
                c1, c2, c3 = st.columns([3, 2, 3])
                with c1:
                    st.markdown(f"**{row['Nama']}**  \nNIS: {row['NIS']}")
                with c2:
                    status = st.selectbox(
                        "Status",
                        ["Hadir", "Sakit", "Izin", "Alpa"],
                        key=f"status_{i}",
                        label_visibility="collapsed",
                    )
                with c3:
                    ket = st.text_input(
                        "Keterangan", key=f"ket_{i}", label_visibility="collapsed",
                        placeholder="Keterangan (opsional)"
                    )
                status_list.append(status)
                keterangan_list.append(ket)

            submitted = st.form_submit_button("💾 Simpan Absensi", use_container_width=True)

        if submitted:
            df_baru = pd.DataFrame({
                "Tanggal": [tanggal.strftime("%Y-%m-%d")] * len(df_kelas),
                "NIS": df_kelas["NIS"],
                "Nama": df_kelas["Nama"],
                "Kelas": df_kelas["Kelas"],
                "Status": status_list,
                "Keterangan": keterangan_list,
            })
            simpan_absensi(df_baru)
            st.success(f"Absensi kelas {kelas_pilih} tanggal {tanggal} berhasil disimpan ke {FILE_ABSENSI}!")
            st.dataframe(df_baru, use_container_width=True)

# ====== MENU: REKAP ABSENSI ======
elif menu == "📊 Rekap Absensi":
    df_absensi = load_absensi()

    if df_absensi.empty:
        st.info("Belum ada data absensi tersimpan.")
    else:
        col1, col2, col3 = st.columns(3)
        with col1:
            filter_tanggal = st.multiselect(
                "Filter Tanggal", sorted(df_absensi["Tanggal"].unique(), reverse=True)
            )
        with col2:
            filter_kelas = st.multiselect(
                "Filter Kelas", sorted(df_absensi["Kelas"].dropna().unique())
            )
        with col3:
            filter_status = st.multiselect(
                "Filter Status", ["Hadir", "Sakit", "Izin", "Alpa"]
            )

        hasil = df_absensi.copy()
        if filter_tanggal:
            hasil = hasil[hasil["Tanggal"].isin(filter_tanggal)]
        if filter_kelas:
            hasil = hasil[hasil["Kelas"].isin(filter_kelas)]
        if filter_status:
            hasil = hasil[hasil["Status"].isin(filter_status)]

        st.subheader("Data Absensi")
        st.dataframe(hasil.sort_values("Tanggal", ascending=False), use_container_width=True)

        st.subheader("Ringkasan per Status")
        ringkasan = hasil["Status"].value_counts().reset_index()
        ringkasan.columns = ["Status", "Jumlah"]
        st.bar_chart(ringkasan.set_index("Status"))

        # Unduh hasil rekap
        from io import BytesIO
        buffer = BytesIO()
        hasil.to_excel(buffer, index=False, engine="openpyxl")
        st.download_button(
            "⬇️ Unduh Rekap (Excel)",
            data=buffer.getvalue(),
            file_name="rekap_absensi.xlsx",
        )

# ====== MENU: REKAP BULANAN ======
elif menu == "📅 Rekap Bulanan":
    df_absensi = load_absensi()

    if df_absensi.empty:
        st.info("Belum ada data absensi tersimpan.")
    else:
        df_absensi["Tanggal"] = pd.to_datetime(df_absensi["Tanggal"])
        df_absensi["Bulan"] = df_absensi["Tanggal"].dt.strftime("%Y-%m")
        df_absensi["Nama Bulan"] = df_absensi["Tanggal"].dt.strftime("%B %Y")

        col1, col2 = st.columns(2)
        with col1:
            daftar_bulan = sorted(df_absensi["Bulan"].unique(), reverse=True)
            label_bulan = dict(zip(df_absensi["Bulan"], df_absensi["Nama Bulan"]))
            bulan_pilih = st.selectbox(
                "Pilih Bulan", daftar_bulan, format_func=lambda b: label_bulan[b]
            )
        with col2:
            daftar_kelas = sorted(df_absensi["Kelas"].dropna().unique())
            kelas_pilih = st.selectbox("Pilih Kelas", ["Semua Kelas"] + daftar_kelas)

        data_bulan = df_absensi[df_absensi["Bulan"] == bulan_pilih]
        if kelas_pilih != "Semua Kelas":
            data_bulan = data_bulan[data_bulan["Kelas"] == kelas_pilih]

        st.subheader(f"Ringkasan Bulan {label_bulan[bulan_pilih]}")

        # Ringkasan total per status
        c1, c2, c3, c4 = st.columns(4)
        for col, status, emoji in zip(
            [c1, c2, c3, c4], ["Hadir", "Sakit", "Izin", "Alpa"], ["✅", "🤒", "📝", "❌"]
        ):
            jumlah = (data_bulan["Status"] == status).sum()
            col.metric(f"{emoji} {status}", jumlah)

        st.markdown("---")
        st.subheader("Rekap per Siswa")

        rekap_siswa = (
            data_bulan.groupby(["NIS", "Nama", "Kelas", "Status"])
            .size()
            .unstack(fill_value=0)
            .reset_index()
        )
        for kolom in ["Hadir", "Sakit", "Izin", "Alpa"]:
            if kolom not in rekap_siswa.columns:
                rekap_siswa[kolom] = 0

        rekap_siswa = rekap_siswa[["NIS", "Nama", "Kelas", "Hadir", "Sakit", "Izin", "Alpa"]]
        rekap_siswa["Total Tidak Hadir"] = (
            rekap_siswa["Sakit"] + rekap_siswa["Izin"] + rekap_siswa["Alpa"]
        )
        rekap_siswa = rekap_siswa.sort_values("Total Tidak Hadir", ascending=False)

        st.dataframe(rekap_siswa, use_container_width=True)

        st.subheader("Grafik Kehadiran per Status (Bulan Ini)")
        grafik = data_bulan["Status"].value_counts().reset_index()
        grafik.columns = ["Status", "Jumlah"]
        st.bar_chart(grafik.set_index("Status"))

        # Unduh rekap bulanan
        from io import BytesIO
        buffer_bulanan = BytesIO()
        rekap_siswa.to_excel(buffer_bulanan, index=False, engine="openpyxl")
        st.download_button(
            "⬇️ Unduh Rekap Bulanan (Excel)",
            data=buffer_bulanan.getvalue(),
            file_name=f"rekap_bulanan_{bulan_pilih}.xlsx",
        )
