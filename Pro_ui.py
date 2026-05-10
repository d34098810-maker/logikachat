import base64
import io
import os
import threading
import socket as sock_lib
import tkinter as tk
from tkinter import filedialog, scrolledtext

import customtkinter as ctk
from PIL import Image, ImageTk

class MainWindow(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.geometry("1000x600")
        self.title("Chat Client")
        
        self.username = "User" + str(hash(str(self)))[-4:]
        self.client_socket = None
        self.running = True
        self.image_refs = []
        self.menu_visible = False
        
        # Налаштування теми (за замовчуванням темна)
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        self.setup_ui()
        self.connect_to_server()
        
        if self.client_socket:
            threading.Thread(target=self.receive_messages, daemon=True).start()
        
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def setup_ui(self):
        # Головний контейнер
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        # ===== БІЧНЕ МЕНЮ =====
        self.menu_frame = ctk.CTkFrame(self, width=250, corner_radius=0)
        self.menu_frame.grid(row=0, column=0, sticky="nsew")
        self.menu_frame.grid_propagate(False)
        
        # Кнопка сховати/показати меню
        self.menu_toggle_btn = ctk.CTkButton(
            self, 
            text="☰", 
            width=40, 
            height=40,
            font=("Arial", 20),
            command=self.toggle_menu
        )
        self.menu_toggle_btn.grid(row=0, column=0, sticky="nw", padx=5, pady=5)
        
        # Сховати меню спочатку
        self.menu_frame.grid_remove()
        
        # Вміст меню
        menu_title = ctk.CTkLabel(
            self.menu_frame, 
            text="⚙️ НАЛАШТУВАННЯ", 
            font=("Arial", 18, "bold")
        )
        menu_title.pack(pady=(20, 20))
        
        # Роздільник
        separator = ctk.CTkFrame(self.menu_frame, height=2, fg_color="gray")
        separator.pack(fill="x", padx=20, pady=10)
        
        # Секція нікнейму
        nick_label = ctk.CTkLabel(
            self.menu_frame, 
            text="👤 Ім'я користувача", 
            font=("Arial", 14, "bold")
        )
        nick_label.pack(pady=(10, 5))
        
        self.nick_entry = ctk.CTkEntry(
            self.menu_frame,
            placeholder_text="Введіть нікнейм",
            width=200,
            height=35
        )
        self.nick_entry.pack(pady=(0, 10))
        self.nick_entry.insert(0, self.username)
        
        self.save_nick_btn = ctk.CTkButton(
            self.menu_frame,
            text="💾 Зберегти нікнейм",
            width=200,
            height=35,
            command=self.save_nickname
        )
        self.save_nick_btn.pack(pady=(0, 20))
        
        # Роздільник
        separator2 = ctk.CTkFrame(self.menu_frame, height=2, fg_color="gray")
        separator2.pack(fill="x", padx=20, pady=10)
        
        # Секція теми
        theme_label = ctk.CTkLabel(
            self.menu_frame, 
            text="🎨 Тема оформлення", 
            font=("Arial", 14, "bold")
        )
        theme_label.pack(pady=(10, 10))
        
        self.theme_var = tk.StringVar(value="dark")
        
        self.dark_theme_btn = ctk.CTkRadioButton(
            self.menu_frame,
            text="🌙 Темна тема",
            variable=self.theme_var,
            value="dark",
            command=lambda: self.change_theme("dark")
        )
        self.dark_theme_btn.pack(pady=(5, 5))
        
        self.light_theme_btn = ctk.CTkRadioButton(
            self.menu_frame,
            text="☀️ Світла тема",
            variable=self.theme_var,
            value="light",
            command=lambda: self.change_theme("light")
        )
        self.light_theme_btn.pack(pady=(5, 20))
        
        # Роздільник
        separator3 = ctk.CTkFrame(self.menu_frame, height=2, fg_color="gray")
        separator3.pack(fill="x", padx=20, pady=10)
        
        # Інформація
        info_label = ctk.CTkLabel(
            self.menu_frame, 
            text="ℹ️ Інформація", 
            font=("Arial", 14, "bold")
        )
        info_label.pack(pady=(10, 5))
        
        self.status_label = ctk.CTkLabel(
            self.menu_frame,
            text="Статус: Підключення...",
            font=("Arial", 12)
        )
        self.status_label.pack(pady=(5, 5))
        
        # ===== ОСНОВНА ОБЛАСТЬ ЧАТУ =====
        self.main_frame = ctk.CTkFrame(self)
        self.main_frame.grid(row=0, column=1, padx=10, pady=10, sticky="nsew")
        self.main_frame.grid_columnconfigure(0, weight=1)
        self.main_frame.grid_rowconfigure(0, weight=1)
        
        # Область повідомлень
        self.text_area = scrolledtext.ScrolledText(
            self.main_frame, 
            wrap=tk.WORD,
            font=("Arial", 11),
            bg="#2b2b2b",
            fg="#ffffff",
            insertbackground="white"
        )
        self.text_area.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        self.text_area.config(state=tk.DISABLED)
        
        # Нижня панель введення
        self.input_frame = ctk.CTkFrame(self.main_frame)
        self.input_frame.grid(row=1, column=0, padx=5, pady=(5, 5), sticky="ew")
        self.input_frame.grid_columnconfigure(0, weight=1)
        
        self.message_entry = ctk.CTkEntry(
            self.input_frame, 
            placeholder_text="Введіть повідомлення...",
            height=40
        )
        self.message_entry.grid(row=0, column=0, padx=(5, 5), sticky="ew")
        self.message_entry.bind("<Return>", lambda e: self.send_message())
        
        self.send_button = ctk.CTkButton(
            self.input_frame, 
            text="📤 Відправити",
            width=100,
            height=40,
            command=self.send_message
        )
        self.send_button.grid(row=0, column=1, padx=(0, 5))
        
        self.open_img_button = ctk.CTkButton(
            self.input_frame,
            text="🖼️ Зображення",
            width=120,
            height=40,
            command=self.open_image
        )
        self.open_img_button.grid(row=0, column=2, padx=(0, 5))
    
    def toggle_menu(self):
        """Показати/сховати бічне меню"""
        if self.menu_visible:
            self.menu_frame.grid_remove()
            self.menu_visible = False
        else:
            self.menu_frame.grid()
            self.menu_visible = True
    
    def save_nickname(self):
        """Зберегти новий нікнейм"""
        new_nick = self.nick_entry.get().strip()
        if new_nick:
            old_nick = self.username
            self.username = new_nick
            
            # Повідомлення про зміну ніка
            self.add_message("Система", f"{old_nick} змінив ім'я на {self.username}", "#FFA500")
            
            # Відправити повідомлення про зміну ніка на сервер
            if self.client_socket:
                try:
                    nick_change_msg = f"Система: {old_nick} змінив ім'я на {self.username}"
                    self.client_socket.sendall(nick_change_msg.encode("utf-8"))
                except:
                    pass
            
            # Оновити статус
            self.status_label.configure(text=f"Статус: Підключено\nНік: {self.username}")
            
            # Показати повідомлення про успіх
            self.add_message("Система", f"Нікнейм змінено на {self.username}", "#4CAF50")
    
    def change_theme(self, theme):
        """Змінити тему оформлення"""
        ctk.set_appearance_mode(theme)
        
        # Зміна кольорів текстової області
        if theme == "dark":
            self.text_area.configure(bg="#2b2b2b", fg="#ffffff", insertbackground="white")
        else:
            self.text_area.configure(bg="#f0f0f0", fg="#000000", insertbackground="black")
        
        # Оновити статус
        theme_name = "темну" if theme == "dark" else "світлу"
        self.add_message("Система", f"Тему змінено на {theme_name}", "#4CAF50")
    
    def connect_to_server(self):
        try:
            self.client_socket = sock_lib.socket(sock_lib.AF_INET, sock_lib.SOCK_STREAM)
            self.client_socket.connect(("localhost", 9090))
            
            welcome_msg = f"{self.username} приєднався до чату"
            self.client_socket.sendall(welcome_msg.encode("utf-8"))
            
            self.add_message("Система", "✅ Підключено до сервера!", "#4CAF50")
            self.status_label.configure(text=f"Статус: Підключено\nНік: {self.username}")
        except Exception as e:
            self.add_message("Система", f"❌ Не вдалося підключитися: {e}", "#FF0000")
            self.client_socket = None
            self.status_label.configure(text=f"Статус: Не підключено\nПомилка: {e}")
    
    def add_message(self, author, message, color="#ffffff", image=None):
        self.text_area.config(state=tk.NORMAL)
        
        # Вставка повідомлення
        self.text_area.insert(tk.END, f"\n{author}: ", "author")
        self.text_area.insert(tk.END, f"{message}\n", "message")
        
        # Налаштування стилів
        self.text_area.tag_config("author", foreground="#4CAF50", font=("Arial", 11, "bold"))
        self.text_area.tag_config("message", foreground=color)
        
        # Вставка зображення
        if image:
            try:
                photo = ImageTk.PhotoImage(image)
                self.text_area.image_create(tk.END, image=photo)
                self.text_area.insert(tk.END, "\n")
                self.image_refs.append(photo)
            except Exception as e:
                self.text_area.insert(tk.END, f"\n[Помилка завантаження зображення: {e}]\n")
        
        self.text_area.see(tk.END)
        self.text_area.config(state=tk.DISABLED)
    
    def send_message(self):
        if not self.client_socket:
            self.add_message("Система", "Немає з'єднання з сервером", "#FF0000")
            return
        
        message = self.message_entry.get().strip()
        if message:
            self.add_message(self.username, message)
            
            full_msg = f"{self.username}: {message}"
            try:
                self.client_socket.sendall(full_msg.encode("utf-8"))
                self.message_entry.delete(0, tk.END)
            except Exception as e:
                self.add_message("Система", f"Помилка: {e}", "#FF0000")
    
    def open_image(self):
        if not self.client_socket:
            self.add_message("Система", "Немає з'єднання з сервером", "#FF0000")
            return
        
        file_path = filedialog.askopenfilename(
            title="Виберіть зображення",
            filetypes=[("Файли зображень", "*.png *.jpg *.jpeg *.gif *.bmp")]
        )
        
        if file_path:
            try:
                with open(file_path, "rb") as f:
                    img_data = f.read()
                
                img_base64 = base64.b64encode(img_data).decode()
                filename = os.path.basename(file_path)
                
                full_msg = f"IMAGE|{self.username}|{filename}|{img_base64}"
                self.client_socket.sendall(full_msg.encode("utf-8"))
                
                pil_img = Image.open(file_path)
                pil_img.thumbnail((300, 300))
                self.add_message(self.username, f"📷 {filename}", image=pil_img)
                
            except Exception as e:
                self.add_message("Система", f"Помилка: {e}", "#FF0000")
    
    def receive_messages(self):
        while self.running and self.client_socket:
            try:
                data = self.client_socket.recv(1024 * 1024)
                if not data:
                    break
                
                message = data.decode("utf-8", errors="ignore")
                self.handle_message(message)
                
            except Exception as e:
                if self.running:
                    self.add_message("Система", f"Помилка прийому: {e}", "#FF0000")
                break
    
    def handle_message(self, message):
        if message.startswith("IMAGE|"):
            parts = message.split("|", 3)
            if len(parts) >= 4:
                author = parts[1]
                filename = parts[2]
                img_base64 = parts[3]
                
                try:
                    img_data = base64.b64decode(img_base64)
                    pil_img = Image.open(io.BytesIO(img_data))
                    pil_img.thumbnail((300, 300))
                    self.add_message(author, f"📷 {filename}", image=pil_img)
                except Exception as e:
                    self.add_message(author, "❌ Помилка завантаження зображення", "#FF0000")
        else:
            if ":" in message:
                parts = message.split(":", 1)
                if len(parts) == 2:
                    author = parts[0]
                    text = parts[1]
                    
                    # Визначення кольору для системних повідомлень
                    if "приєднався" in text or "підключено" in text:
                        self.add_message(author, text, "#4CAF50")
                    elif "змінив" in text:
                        self.add_message(author, text, "#FFA500")
                    else:
                        self.add_message(author, text)
            else:
                self.add_message("Невідомий", message)
    
    def on_closing(self):
        if self.client_socket:
            try:
                leave_msg = f"{self.username} покинув чат"
                self.client_socket.sendall(leave_msg.encode("utf-8"))
            except:
                pass
        
        self.running = False
        if self.client_socket:
            try:
                self.client_socket.close()
            except:
                pass
        self.destroy()

if __name__ == "__main__":
    win = MainWindow()
    win.mainloop()