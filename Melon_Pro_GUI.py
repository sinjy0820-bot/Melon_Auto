import customtkinter as ctk
import requests
from bs4 import BeautifulSoup
import pandas as pd
import os
import sys
import unicodedata
from datetime import datetime, timedelta
from tkinter import messagebox
from PIL import Image, ImageTk  # ImageTk 추가됨
import time

# --- 디자인 설정 ---
CJ_BLUE = "#004b93"      # CJ 블루
CJ_DARK_BLUE = "#003466" # 버튼 호버용
CARD_BG = "#2b2b2b"      # 섹션 배경
TEXT_MAIN = "#ffffff"

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

def clean_text(text):
    if not isinstance(text, str): return ""
    return unicodedata.normalize('NFC', text).strip()

def find_real_master_file(folder_path, category_name):
    if not os.path.exists(folder_path): return None
    category_name = clean_text(category_name)
    all_files = os.listdir(folder_path)
    valid_masters = []
    for f in all_files:
        n_name = clean_text(f)
        if category_name in n_name and n_name.endswith('.xlsx') and '당일' not in n_name:
            valid_masters.append(n_name)
    if not valid_masters: return None
    valid_masters.sort()
    return os.path.join(folder_path, valid_masters[-1])

class MelonApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # ✨ [1] 프로그램 제목 설정
        self.title("CJ Olivenetworks Music Automation")
        self.geometry("700x630")
        self.configure(fg_color="#1a1a1a")

        # 경로 설정 (로고 파일 위치 찾기)
        if getattr(sys, 'frozen', False):
            self.base_dir = os.path.dirname(sys.executable)
            self.logo_path = os.path.join(sys._MEIPASS, "CJ_Logo.png") if hasattr(sys, "_MEIPASS") else "CJ_Logo.png"
        else:
            self.base_dir = os.path.dirname(os.path.abspath(__file__))
            self.logo_path = os.path.join(self.base_dir, "CJ_Logo.png")

        # ✨ [2] 창 아이콘 설정 (제목 옆에 나오는 작은 로고)
        try:
            icon_image = Image.open(self.logo_path)
            self.icon_photo = ImageTk.PhotoImage(icon_image)
            self.wm_iconphoto(False, self.icon_photo)
        except Exception as e:
            print(f"아이콘 로드 실패: {e}")

        # --- 상단 헤더 ---
        self.header_card = ctk.CTkFrame(self, fg_color=CARD_BG, height=80, corner_radius=0)
        self.header_card.pack(fill="x", side="top")

        # 메인 로고 로드 (화질 유지)
        self.load_logo_to_ui()

        # 시계
        self.clock_label = ctk.CTkLabel(self.header_card, text="", font=("Malgun Gothic", 15), text_color="#bbbbbb")
        self.clock_label.place(relx=0.95, rely=0.5, anchor="e")
        self.update_clock()

        # --- 메인 컨텐츠 ---
        self.container = ctk.CTkFrame(self, fg_color="transparent")
        self.container.pack(fill="both", expand=True, padx=40, pady=25)

        self.title_label = ctk.CTkLabel(self.container, text="Music Playlist Automation", 
                                        font=("Malgun Gothic", 28, "bold"), text_color=TEXT_MAIN)
        self.title_label.pack(pady=(0, 20), anchor="w")

        # 로그 박스
        self.log_card = ctk.CTkFrame(self.container, fg_color="#000000", corner_radius=10, border_width=1, border_color="#333333")
        self.log_card.pack(fill="x", pady=(0, 20))
        self.status_box = ctk.CTkTextbox(self.log_card, width=620, height=110, fg_color="transparent", font=("Consolas", 13), text_color="#00ff00")
        self.status_box.pack(padx=15, pady=15)
        self.log("System Ready. CJ OliveNetworks Music Automation.")

        # 버튼들
        self.btn_container = ctk.CTkFrame(self.container, fg_color="transparent")
        self.btn_container.pack(fill="both", expand=True)

        buttons = [
            ("[1] 매칭: HOT100", '1', CJ_BLUE), ("[2] 매칭: 국내종합", '2', CJ_BLUE), ("[3] 매칭: 해외팝", '3', CJ_BLUE),
            ("[4] 추출: HOT100", '4', "#444444"), ("[5] 추출: 국내종합", '5', "#444444"), ("[6] 추출: 해외팝", '6', "#444444")
        ]

        for i, (txt, val, color) in enumerate(buttons):
            btn = ctk.CTkButton(self.btn_container, text=txt, font=("Malgun Gothic", 15, "bold"),
                                fg_color=color, hover_color=CJ_DARK_BLUE, 
                                height=55, corner_radius=10,
                                command=lambda v=val: self.start_work(v))
            btn.grid(row=i//3, column=i%3, padx=8, pady=8, sticky="nsew")
        
        self.btn_container.grid_columnconfigure((0, 1, 2), weight=1)

    def load_logo_to_ui(self):
        """UI 내부에 들어가는 로고를 선명하게 로드합니다."""
        try:
            # 뭉개짐 방지를 위해 원본을 읽은 후 세심하게 리사이징
            img = Image.open(self.logo_path).convert("RGBA")
            target_w, target_h = (115, 100) # 로고 비율에 맞춰 미세 조정
            img = img.resize((target_w, target_h), Image.Resampling.LANCZOS)
            
            self.logo_ctk = ctk.CTkImage(light_image=img, dark_image=img, size=(target_w, target_h))
            self.logo_label = ctk.CTkLabel(self.header_card, image=self.logo_ctk, text="")
            self.logo_label.place(relx=0.04, rely=0.5, anchor="w")
        except:
            self.logo_label = ctk.CTkLabel(self.header_card, text="CJ OLIVENETWORKS", 
                                           font=("Malgun Gothic", 20, "bold"), text_color=CJ_BLUE)
            self.logo_label.place(relx=0.04, rely=0.5, anchor="w")

    def update_clock(self):
        self.clock_label.configure(text=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        self.after(1000, self.update_clock)

    def log(self, message):
        self.status_box.insert("end", f"> {message}\n")
        self.status_box.see("end")

    def start_work(self, choice):
        base_dir = self.base_dir
        if choice in ['1', '2', '3']:
            main_folder = "주간_Melon100_Playlist"; mode = "매칭"
        else:
            main_folder = "당일_Melon100_Playlist"; mode = "당일"
        
        if choice in ['1', '4']: 
            chart_name = 'HOT100'; sub_folder = 'HOT100'; url = 'https://www.melon.com/chart/hot100/index.htm'
        elif choice in ['2', '5']: 
            chart_name = '국내종합'; sub_folder = '국내'; url = 'https://www.melon.com/chart/week/index.htm?classCd=DP0100'
        elif choice in ['3', '6']: 
            chart_name = '해외팝'; sub_folder = '해외'; url = 'https://www.melon.com/chart/week/index.htm?classCd=GN0900'

        target_folder = os.path.join(base_dir, main_folder, sub_folder)
        os.makedirs(target_folder, exist_ok=True)

        try:
            self.log(f"🚀 {chart_name} {mode} 시작...")
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
            response = requests.get(url, headers=headers)
            soup = BeautifulSoup(response.text, 'html.parser')
            songs = soup.select('tr.lst50, tr.lst100')
            
            song_list = []
            for i, song in enumerate(songs, 1):
                title = song.select_one('div.ellipsis.rank01 a').text
                artist = song.select_one('div.ellipsis.rank02 a').text
                album_el = song.select_one('div.ellipsis.rank03 a')
                album = album_el.text if album_el else "정보없음"
                song_list.append({'순위': i, '곡명': clean_text(title), '아티스트': clean_text(artist), '앨범명': clean_text(album)})
            
            new_df = pd.DataFrame(song_list)
            today_str = datetime.now().strftime('%y%m%d')

            if mode == "매칭":
                master_file = find_real_master_file(target_folder, chart_name)
                if not master_file:
                    messagebox.showerror("에러", "마스터 파일을 찾을 수 없습니다.")
                    return
                master_df = pd.read_excel(master_file)
                master_df['곡명'] = master_df['곡명'].apply(clean_text)
                master_df['아티스트'] = master_df['아티스트'].apply(clean_text)
                master_sub = master_df[['곡명', '아티스트', '비고']].drop_duplicates(['곡명', '아티스트'])
                final_df = pd.merge(new_df, master_sub, on=['곡명', '아티스트'], how='left')
                final_df['비고'] = final_df['비고'].fillna('신규 (검토 필요)')
                start_date = datetime.now() - timedelta(days=6)
                output_name = f"{chart_name}_TOP100_{start_date.strftime('%y%m%d')}~{today_str}.xlsx"
            else:
                final_df = new_df
                output_name = f"{chart_name}_TOP100_당일_{today_str}.xlsx"

            save_path = os.path.join(target_folder, output_name)
            final_df.to_excel(save_path, index=False)
            self.log(f"✅ 저장 완료: {output_name}")
            os.startfile(target_folder)
            messagebox.showinfo("완료", f"파일 생성 완료 : {output_name}")
        except Exception as e:
            self.log(f"❌ 에러: {e}")

if __name__ == "__main__":
    app = MelonApp()
    app.mainloop()