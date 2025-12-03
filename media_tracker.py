import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import os
import shutil
from datetime import datetime
import csv


class MediaTracker:
    def __init__(self):
        # Создаем основные папки
        self.create_folders()

        # Инициализируем базу данных
        self.init_database()

        # Создаем главное окно
        self.root = tk.Tk()
        self.root.title("Мой Медиа-Трекер v1.0")
        self.root.geometry("1100x700")

        # Переменные
        self.current_id = None
        self.current_image = None

        # Создаем интерфейс
        self.create_interface()

        # Загружаем данные
        self.load_media_list()

        # Запускаем приложение
        self.root.mainloop()

    def create_folders(self):
        """Создает необходимые папки"""
        folders = ['data', 'images', 'exports']
        for folder in folders:
            os.makedirs(folder, exist_ok=True)

    def init_database(self):
        """Инициализирует базу данных SQLite"""
        self.conn = sqlite3.connect('data/media.db')
        self.cursor = self.conn.cursor()

        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS media (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                type TEXT NOT NULL,
                description TEXT,
                year INTEGER,
                country TEXT,
                rating REAL DEFAULT 0,
                status TEXT,
                image_path TEXT,
                genres TEXT,
                duration INTEGER,
                episodes INTEGER,
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        self.conn.commit()

    def create_interface(self):
        """Создает графический интерфейс"""
        # Главный контейнер
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # Настройка сетки
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(0, weight=1)

        # ===== ЛЕВАЯ ПАНЕЛЬ (Список) =====
        left_panel = ttk.Frame(main_frame)
        left_panel.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 10))

        # Панель управления списком
        control_frame = ttk.Frame(left_panel)
        control_frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(control_frame, text="Поиск:").pack(side=tk.LEFT)
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(control_frame, textvariable=self.search_var, width=20)
        self.search_entry.pack(side=tk.LEFT, padx=5)
        self.search_entry.bind('<KeyRelease>', lambda e: self.load_media_list())

        # Фильтр по типу
        ttk.Label(control_frame, text="Тип:").pack(side=tk.LEFT, padx=(10, 0))
        self.filter_var = tk.StringVar(value="Все")
        filter_combo = ttk.Combobox(control_frame, textvariable=self.filter_var,
                                    values=["Все", "Фильм", "Сериал", "Мультфильм",
                                            "Книга", "Игра", "Другое"],
                                    state="readonly", width=12)
        filter_combo.pack(side=tk.LEFT, padx=5)
        filter_combo.bind('<<ComboboxSelected>>', lambda e: self.load_media_list())

        # Список медиа
        list_frame = ttk.LabelFrame(left_panel, text="Моя медиатека", padding="5")
        list_frame.pack(fill=tk.BOTH, expand=True)

        # Treeview для отображения списка
        columns = ('title', 'year', 'rating', 'type')
        self.tree = ttk.Treeview(list_frame, columns=columns, show='tree headings', height=20)

        # Настройка колонок
        self.tree.heading('#0', text='#')
        self.tree.column('#0', width=40, stretch=False)

        self.tree.heading('title', text='Название')
        self.tree.column('title', width=200)

        self.tree.heading('year', text='Год')
        self.tree.column('year', width=60, anchor=tk.CENTER)

        self.tree.heading('rating', text='Оценка')
        self.tree.column('rating', width=80, anchor=tk.CENTER)

        self.tree.heading('type', text='Тип')
        self.tree.column('type', width=80)

        # Скроллбар
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))

        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)

        self.tree.bind('<<TreeviewSelect>>', self.on_item_select)

        # Кнопки управления списком
        btn_frame = ttk.Frame(left_panel)
        btn_frame.pack(fill=tk.X, pady=(10, 0))

        ttk.Button(btn_frame, text="+ Новый", command=self.new_item,
                   width=12).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="📥 Импорт", command=self.import_csv,
                   width=12).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="📤 Экспорт", command=self.export_csv,
                   width=12).pack(side=tk.LEFT, padx=2)

        # ===== ПРАВАЯ ПАНЕЛЬ (Детали) =====
        right_panel = ttk.Frame(main_frame)
        right_panel.grid(row=0, column=1, sticky=(tk.W, tk.E, tk.N, tk.S))

        # Заголовок - теперь это поле ввода
        title_frame = ttk.Frame(right_panel)
        title_frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(title_frame, text="Название:",
                  font=('Arial', 11, 'bold')).pack(anchor=tk.W)
        self.title_var = tk.StringVar(value="Новый элемент")
        self.title_entry = ttk.Entry(title_frame, textvariable=self.title_var,
                                     font=('Arial', 12))
        self.title_entry.pack(fill=tk.X, pady=(5, 0))

        # Верхняя часть: изображение + основная информация
        top_frame = ttk.Frame(right_panel)
        top_frame.pack(fill=tk.X, pady=(0, 10))

        # Изображение
        image_frame = ttk.LabelFrame(top_frame, text="Постер / Обложка")
        image_frame.pack(side=tk.LEFT, padx=(0, 15))

        self.image_label = ttk.Label(image_frame, text="Нет изображения\n\n📁",
                                     width=25,
                                     relief=tk.SUNKEN, anchor=tk.CENTER,
                                     background='#f0f0f0')
        self.image_label.pack(padx=10, pady=10)

        img_btn_frame = ttk.Frame(image_frame)
        img_btn_frame.pack(fill=tk.X, padx=10, pady=(0, 10))

        ttk.Button(img_btn_frame, text="Выбрать",
                   command=self.select_image, width=10).pack(side=tk.LEFT, padx=2)
        ttk.Button(img_btn_frame, text="Удалить",
                   command=self.clear_image, width=10).pack(side=tk.LEFT, padx=2)

        # Основная информация (форма)
        info_frame = ttk.LabelFrame(top_frame, text="Основная информация")
        info_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Создаем форму с полями
        self.create_form(info_frame)

        # Описание
        desc_frame = ttk.LabelFrame(right_panel, text="Описание")
        desc_frame.pack(fill=tk.X, pady=(0, 10))

        self.desc_text = tk.Text(desc_frame, wrap=tk.WORD, font=('Arial', 10))
        self.desc_text.configure(height=4)
        desc_scroll = ttk.Scrollbar(desc_frame, command=self.desc_text.yview)
        self.desc_text.configure(yscrollcommand=desc_scroll.set)

        self.desc_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        desc_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # Мои заметки
        notes_frame = ttk.LabelFrame(right_panel, text="Мои заметки и отзыв")
        notes_frame.pack(fill=tk.BOTH, expand=True)

        self.notes_text = tk.Text(notes_frame, wrap=tk.WORD, font=('Arial', 10))
        self.notes_text.configure(height=6)
        notes_scroll = ttk.Scrollbar(notes_frame, command=self.notes_text.yview)
        self.notes_text.configure(yscrollcommand=notes_scroll.set)

        self.notes_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        notes_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # Кнопки действий
        action_frame = ttk.Frame(right_panel)
        action_frame.pack(fill=tk.X, pady=(15, 0))

        ttk.Button(action_frame, text="💾 Сохранить",
                   command=self.save_item).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="🗑️ Удалить",
                   command=self.delete_item).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="🧹 Очистить",
                   command=self.clear_form).pack(side=tk.LEFT, padx=5)

    def create_form(self, parent):
        """Создает форму с полями ввода"""
        # Тип медиа
        row1 = ttk.Frame(parent)
        row1.pack(fill=tk.X, pady=5)
        ttk.Label(row1, text="Тип:", width=12).pack(side=tk.LEFT)
        self.type_var = tk.StringVar(value="Фильм")
        type_combo = ttk.Combobox(row1, textvariable=self.type_var,
                                  values=["Фильм", "Сериал", "Мультфильм",
                                          "Книга", "Игра", "Другое"],
                                  state="readonly", width=20)
        type_combo.pack(side=tk.LEFT)

        ttk.Label(row1, text="Год:", width=8).pack(side=tk.LEFT, padx=(20, 0))
        self.year_var = tk.StringVar(value=str(datetime.now().year))
        ttk.Entry(row1, textvariable=self.year_var, width=10).pack(side=tk.LEFT)

        # Страна и оценка
        row2 = ttk.Frame(parent)
        row2.pack(fill=tk.X, pady=5)
        ttk.Label(row2, text="Страна:", width=12).pack(side=tk.LEFT)
        self.country_var = tk.StringVar()
        ttk.Entry(row2, textvariable=self.country_var, width=25).pack(side=tk.LEFT)

        ttk.Label(row2, text="Оценка:", width=8).pack(side=tk.LEFT, padx=(20, 0))
        self.rating_var = tk.DoubleVar(value=0.0)
        rating_frame = ttk.Frame(row2)
        rating_frame.pack(side=tk.LEFT)
        ttk.Scale(rating_frame, from_=0, to=10, variable=self.rating_var,
                  orient=tk.HORIZONTAL, length=120).pack(side=tk.LEFT)
        ttk.Label(rating_frame, textvariable=self.rating_var,
                  width=4).pack(side=tk.LEFT, padx=5)

        # Статус и жанры
        row3 = ttk.Frame(parent)
        row3.pack(fill=tk.X, pady=5)
        ttk.Label(row3, text="Статус:", width=12).pack(side=tk.LEFT)
        self.status_var = tk.StringVar(value="Запланировано")
        status_combo = ttk.Combobox(row3, textvariable=self.status_var,
                                    values=["Запланировано", "Смотрю/Читаю",
                                            "Завершено", "Брошено", "Отложено"],
                                    state="readonly", width=20)
        status_combo.pack(side=tk.LEFT)

        ttk.Label(row3, text="Жанры:", width=8).pack(side=tk.LEFT, padx=(20, 0))
        self.genres_var = tk.StringVar()
        ttk.Entry(row3, textvariable=self.genres_var, width=25).pack(side=tk.LEFT)

        # Длительность и эпизоды
        row4 = ttk.Frame(parent)
        row4.pack(fill=tk.X, pady=5)
        ttk.Label(row4, text="Длительность:", width=12).pack(side=tk.LEFT)
        self.duration_var = tk.StringVar()
        ttk.Entry(row4, textvariable=self.duration_var, width=15).pack(side=tk.LEFT)
        ttk.Label(row4, text="мин./стр.").pack(side=tk.LEFT, padx=5)

        ttk.Label(row4, text="Эпизоды:", width=8).pack(side=tk.LEFT, padx=(20, 0))
        self.episodes_var = tk.StringVar()
        ttk.Entry(row4, textvariable=self.episodes_var, width=15).pack(side=tk.LEFT)

    def load_media_list(self):
        """Загружает список медиа в Treeview"""
        # Очищаем текущий список
        for item in self.tree.get_children():
            self.tree.delete(item)

        # Получаем параметры фильтрации
        search_text = self.search_var.get().strip()
        filter_type = self.filter_var.get()

        # Формируем SQL запрос
        if filter_type == "Все":
            if search_text:
                query = '''
                    SELECT id, title, year, rating, type 
                    FROM media 
                    WHERE title LIKE ? OR description LIKE ? OR genres LIKE ?
                    ORDER BY updated_at DESC
                '''
                params = (f'%{search_text}%', f'%{search_text}%', f'%{search_text}%')
            else:
                query = 'SELECT id, title, year, rating, type FROM media ORDER BY updated_at DESC'
                params = ()
        else:
            if search_text:
                query = '''
                    SELECT id, title, year, rating, type 
                    FROM media 
                    WHERE type = ? AND (title LIKE ? OR description LIKE ? OR genres LIKE ?)
                    ORDER BY updated_at DESC
                '''
                params = (filter_type, f'%{search_text}%', f'%{search_text}%', f'%{search_text}%')
            else:
                query = 'SELECT id, title, year, rating, type FROM media WHERE type = ? ORDER BY updated_at DESC'
                params = (filter_type,)

        # Выполняем запрос
        self.cursor.execute(query, params)
        items = self.cursor.fetchall()

        # Заполняем Treeview
        for i, item in enumerate(items, 1):
            rating = f"⭐ {item[3]}" if item[3] and float(item[3]) > 0 else "—"
            self.tree.insert('', 'end', iid=item[0],
                             values=(item[1], item[2], rating, item[4]))

        # Обновляем статус
        self.update_status(f"Найдено элементов: {len(items)}")

    def update_status(self, message):
        """Обновляет статусную строку"""
        if hasattr(self, 'status_label'):
            self.status_label.config(text=message)
        else:
            # Создаем статусную строку если ее нет
            self.status_label = ttk.Label(self.root, text=message,
                                          relief=tk.SUNKEN, anchor=tk.W)
            self.status_label.grid(row=1, column=0, sticky=(tk.W, tk.E), padx=10, pady=(0, 10))

    def on_item_select(self, event):
        """Обрабатывает выбор элемента из списка"""
        selection = self.tree.selection()
        if selection:
            item_id = selection[0]
            self.load_item(item_id)

    def load_item(self, item_id):
        """Загружает данные выбранного элемента"""
        self.cursor.execute('SELECT * FROM media WHERE id = ?', (item_id,))
        item = self.cursor.fetchone()

        if item:
            self.current_id = item[0]
            self.title_var.set(item[1])  # Устанавливаем название в поле ввода
            self.type_var.set(item[2])
            self.desc_text.delete(1.0, tk.END)
            self.desc_text.insert(1.0, item[3] or "")
            self.year_var.set(str(item[4]))
            self.country_var.set(item[5] or "")
            self.rating_var.set(float(item[6] or 0))
            self.status_var.set(item[7])
            self.genres_var.set(item[9] or "")
            self.duration_var.set(str(item[10] or ""))
            self.episodes_var.set(str(item[11] or ""))
            self.notes_text.delete(1.0, tk.END)
            self.notes_text.insert(1.0, item[12] or "")

            # Загружаем изображение
            self.current_image = item[8]
            self.update_image_display()

    def update_image_display(self):
        """Обновляет отображение изображения"""
        if self.current_image and os.path.exists(self.current_image):
            try:
                # Пытаемся загрузить изображение
                from PIL import Image, ImageTk
                img = Image.open(self.current_image)
                img.thumbnail((180, 250))
                photo = ImageTk.PhotoImage(img)
                self.image_label.config(image=photo, text="")
                self.image_label.image = photo
            except:
                # Если не удалось загрузить изображение
                self.image_label.config(image="", text="Ошибка\nзагрузки\n\n⚠️")
        else:
            self.image_label.config(image="", text="Нет\nизображения\n\n📁")

    def select_image(self):
        """Позволяет выбрать изображение"""
        file_types = [
            ("Изображения", "*.png *.jpg *.jpeg *.bmp"),
            ("Все файлы", "*.*")
        ]

        file_path = filedialog.askopenfilename(
            title="Выберите изображение",
            filetypes=file_types
        )

        if file_path:
            self.current_image = file_path
            self.update_image_display()

    def clear_image(self):
        """Очищает текущее изображение"""
        self.current_image = None
        self.update_image_display()

    def save_item(self):
        """Сохраняет текущий элемент в базу данных"""
        # Собираем данные из полей
        title = self.title_var.get().strip()  # Получаем название из поля ввода

        if not title or title == "Новый элемент":
            messagebox.showwarning("Внимание", "Введите название!")
            self.title_entry.focus()
            return

        # Проверяем год
        try:
            year = int(self.year_var.get())
            if year < 1900 or year > datetime.now().year + 5:
                raise ValueError
        except:
            messagebox.showwarning("Внимание", "Введите корректный год (1900-2025)!")
            return

        data = (
            title,  # Используем title из поля ввода
            self.type_var.get(),
            self.desc_text.get(1.0, tk.END).strip(),
            year,
            self.country_var.get().strip(),
            float(self.rating_var.get()),
            self.status_var.get(),
            self.current_image or "",
            self.genres_var.get().strip(),
            int(self.duration_var.get()) if self.duration_var.get().strip().isdigit() else None,
            int(self.episodes_var.get()) if self.episodes_var.get().strip().isdigit() else None,
            self.notes_text.get(1.0, tk.END).strip()
        )

        try:
            if self.current_id:
                # Обновляем существующую запись
                self.cursor.execute('''
                    UPDATE media SET
                    title=?, type=?, description=?, year=?, country=?, rating=?,
                    status=?, image_path=?, genres=?, duration=?, episodes=?, notes=?,
                    updated_at=CURRENT_TIMESTAMP
                    WHERE id=?
                ''', data + (self.current_id,))
                message = "Элемент обновлен!"
            else:
                # Создаем новую запись
                self.cursor.execute('''
                    INSERT INTO media 
                    (title, type, description, year, country, rating, status,
                     image_path, genres, duration, episodes, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', data)
                self.current_id = self.cursor.lastrowid
                message = "Элемент добавлен!"

                # Копируем изображение если оно есть
                if self.current_image and os.path.exists(self.current_image):
                    ext = os.path.splitext(self.current_image)[1]
                    new_path = f"images/{self.current_id}{ext}"
                    shutil.copy2(self.current_image, new_path)
                    self.cursor.execute('UPDATE media SET image_path=? WHERE id=?',
                                        (new_path, self.current_id))
                    self.current_image = new_path

            self.conn.commit()
            messagebox.showinfo("Успех", message)

            # Обновляем список и очищаем форму
            self.load_media_list()
            self.clear_form()

        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить:\n{str(e)}")

    def new_item(self):
        """Создает новый элемент"""
        self.clear_form()

    def clear_form(self):
        """Очищает форму для создания нового элемента"""
        self.current_id = None
        self.title_var.set("")  # Очищаем поле названия
        self.title_entry.focus()  # Ставим курсор в поле названия
        self.type_var.set("Фильм")
        self.desc_text.delete(1.0, tk.END)
        self.year_var.set(str(datetime.now().year))
        self.country_var.set("")
        self.rating_var.set(0.0)
        self.status_var.set("Запланировано")
        self.genres_var.set("")
        self.duration_var.set("")
        self.episodes_var.set("")
        self.notes_text.delete(1.0, tk.END)
        self.current_image = None
        self.update_image_display()

        # Снимаем выделение в списке
        if hasattr(self, 'tree'):
            self.tree.selection_remove(self.tree.selection())

    def delete_item(self):
        """Удаляет выбранный элемент"""
        if not self.current_id:
            messagebox.showwarning("Внимание", "Не выбран элемент для удаления!")
            return

        if messagebox.askyesno("Подтверждение",
                               f"Удалить '{self.title_var.get()}'?"):
            try:
                self.cursor.execute('DELETE FROM media WHERE id=?', (self.current_id,))
                self.conn.commit()

                # Удаляем связанное изображение если оно есть
                if self.current_image and os.path.exists(self.current_image):
                    try:
                        os.remove(self.current_image)
                    except:
                        pass

                messagebox.showinfo("Успех", "Элемент удален!")
                self.load_media_list()
                self.clear_form()

            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось удалить:\n{str(e)}")

    def export_csv(self):
        """Экспортирует данные в CSV файл"""
        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV файлы", "*.csv"), ("Все файлы", "*.*")],
            initialfile=f"media_export_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
        )

        if file_path:
            try:
                # Получаем все данные
                self.cursor.execute('SELECT * FROM media ORDER BY type, title')
                items = self.cursor.fetchall()

                # Заголовки колонок
                headers = ['ID', 'Название', 'Тип', 'Описание', 'Год', 'Страна',
                           'Оценка', 'Статус', 'Жанры', 'Длительность', 'Эпизоды',
                           'Заметки', 'Дата создания', 'Дата обновления']

                # Сохраняем в CSV
                with open(file_path, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    writer.writerow(headers)

                    for item in items:
                        # Преобразуем кортеж в список и обрабатываем None значения
                        row = list(item)
                        # Убираем путь к изображению из экспорта
                        row[8] = ''
                        writer.writerow(row)

                messagebox.showinfo("Успех", f"Данные экспортированы в:\n{file_path}")

            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось экспортировать:\n{str(e)}")

    def import_csv(self):
        """Импортирует данные из CSV файла"""
        file_path = filedialog.askopenfilename(
            filetypes=[("CSV файлы", "*.csv"), ("Все файлы", "*.*")]
        )

        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    reader = csv.reader(f)
                    headers = next(reader)  # Пропускаем заголовки

                    imported_count = 0
                    for row in reader:
                        if len(row) >= 13:  # Проверяем, что достаточно данных
                            try:
                                # Подготавливаем данные для вставки
                                data = (
                                    row[1],  # title
                                    row[2],  # type
                                    row[3],  # description
                                    int(row[4]) if row[4].strip().isdigit() else datetime.now().year,
                                    row[5],  # country
                                    float(row[6]) if row[6].strip() else 0.0,
                                    row[7],  # status
                                    "",  # image_path
                                    row[8],  # genres
                                    int(row[9]) if row[9].strip().isdigit() else None,
                                    int(row[10]) if row[10].strip().isdigit() else None,
                                    row[11]  # notes
                                )

                                # Вставляем в базу данных
                                self.cursor.execute('''
                                    INSERT INTO media 
                                    (title, type, description, year, country, rating, 
                                     status, image_path, genres, duration, episodes, notes)
                                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                                ''', data)
                                imported_count += 1

                            except Exception as e:
                                print(f"Ошибка при импорте строки: {e}")

                    self.conn.commit()
                    messagebox.showinfo("Успех", f"Импортировано элементов: {imported_count}")
                    self.load_media_list()

            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось импортировать:\n{str(e)}")


# ========== ЗАПУСК ПРИЛОЖЕНИЯ ==========
if __name__ == "__main__":
    # Проверяем наличие Pillow для работы с изображениями
    try:
        from PIL import Image, ImageTk

        HAS_PILLOW = True
    except ImportError:
        HAS_PILLOW = False
        print("ВНИМАНИЕ: Pillow не установлен. Установите его для полной функциональности:")
        print("pip install Pillow")
        print("Работа с изображениями будет ограничена.")

    # Запускаем приложение
    app = MediaTracker()