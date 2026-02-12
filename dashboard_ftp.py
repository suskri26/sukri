import streamlit as st
import pandas as pd
from ftplib import FTP
import io
from PIL import Image

# ==========================================
# 1. KONFIGURASI SERVER
# ==========================================
FTP_HOST = "cc.sukri.fun"
FTP_USER = "sukri"          # Sesuaikan User
FTP_PASS = "123"          # Sesuaikan Password

# ==========================================
# 2. STATE MANAGEMENT (PENTING!)
# ==========================================
# Kita pakai session_state agar Python ingat kita sedang di folder mana
if 'current_path' not in st.session_state:
    st.session_state.current_path = "/"

# ==========================================
# 3. FUNGSI FTP
# ==========================================
def connect_ftp():
    try:
        ftp = FTP()
        ftp.connect(FTP_HOST, 21)
        ftp.login(FTP_USER, FTP_PASS)
        return ftp
    except Exception as e:
        st.error(f"Gagal koneksi: {e}")
        return None

def get_file_content(ftp, filename):
    try:
        flo = io.BytesIO()
        ftp.retrbinary('RETR ' + filename, flo.write)
        flo.seek(0)
        return flo
    except Exception as e:
        return None

def is_directory(ftp, item_name):
    # Trik Cek Folder: Coba masuk (CWD). Kalau sukses = Folder.
    original_cwd = ftp.pwd()
    try:
        ftp.cwd(item_name)
        ftp.cwd(original_cwd) # Balik lagi
        return True
    except:
        return False

# ==========================================
# 4. TAMPILAN DASHBOARD (UI)
# ==========================================
st.set_page_config(page_title="File Manager FTP", layout="wide")
st.title("📂 File Manager & Downloader")

# --- KONEKSI UTAMA ---
ftp = connect_ftp()

if ftp:
    # Pindah ke folder sesuai memori session
    try:
        ftp.cwd(st.session_state.current_path)
    except:
        # Kalau error (misal folder dihapus), balik ke root
        st.session_state.current_path = "/"
        ftp.cwd("/")

    # Tampilkan Lokasi Sekarang
    col1, col2 = st.columns([3, 1])
    col1.info(f"📍 Lokasi: `{st.session_state.current_path}`")
    
    # Tombol Back / Naik Folder
    if st.session_state.current_path != "/":
        if col2.button("⬆️ Kembali / Up"):
            ftp.cwd("..")
            st.session_state.current_path = ftp.pwd()
            st.rerun()

    # Ambil Daftar File
    try:
        items = ftp.nlst()
    except:
        items = []

    if not items:
        st.warning("Folder ini kosong.")
    else:
        # --- LIST FILE & NAVIGASI ---
        st.write("---")
        selected_item = st.selectbox("Pilih Item:", ["-- Pilih --"] + items)

        if selected_item != "-- Pilih --":
            
            # Cek apakah ini Folder atau File?
            if is_directory(ftp, selected_item):
                st.info(f"📂 Ini adalah folder: **{selected_item}**")
                if st.button(f"Masuk ke {selected_item} ➡️"):
                    new_path = f"{st.session_state.current_path}/{selected_item}".replace("//", "/")
                    st.session_state.current_path = new_path
                    st.rerun() # Refresh halaman
            
            else:
                # INI ADALAH FILE
                st.success(f"📄 File Terpilih: {selected_item}")
                
                # --- FITUR DOWNLOAD & PREVIEW ---
                with st.spinner('Sedang mengambil data...'):
                    file_data = get_file_content(ftp, selected_item)
                
                if file_data:
                    # 1. TOMBOL DOWNLOAD (YANG KAMU MINTA)
                    st.download_button(
                        label="⬇️ Download File Ini",
                        data=file_data,
                        file_name=selected_item,
                        mime="application/octet-stream"
                    )

                    # 2. PREVIEW DATA
                    st.write("---")
                    st.subheader("👁️ Preview Isi File")
                    
                    ext = selected_item.split('.')[-1].lower()
                    try:
                        if ext in ['csv', 'xlsx']:
                            if ext == 'csv': df = pd.read_csv(file_data)
                            else: df = pd.read_excel(file_data)
                            st.dataframe(df, use_container_width=True)
                        
                        elif ext in ['png', 'jpg', 'jpeg']:
                            st.image(Image.open(file_data))
                        
                        elif ext in ['txt', 'md', 'py', 'json', 'log']:
                            content = file_data.getvalue().decode('utf-8', errors='ignore')
                            st.text_area("Isi Text:", content, height=300)
                        else:
                            st.info("Preview tidak tersedia, tapi bisa didownload.")
                    except Exception as e:
                        st.warning(f"Gagal menampilkan preview (File mungkin korup/format beda). Error: {e}")

    ftp.quit()