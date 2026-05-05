import tkinter as tk
from tkinter import ttk, messagebox
import requests
import json
from datetime import datetime
from threading import Thread

# Доступные валюты (расширяемый список)
CURRENCIES = ["USD", "EUR", "RUB", "GBP", "JPY", "CNY", "CHF", "CAD", "AUD", "TRY", "INR"]

class CurrencyConverter:
    def __init__(self, root):
        self.root = root
        self.root.title("Currency Converter")
        self.root.geometry("700x500")
        self.root.resizable(False, False)

        # История конвертаций (список словарей)
        self.history = []
        self.history_file = "history.json"

        # Загружаем историю из файла (если есть)
        self.load_history()

        # Создаём интерфейс
        self.create_widgets()

        # Обновляем таблицу истории
        self.update_history_table()

    def create_widgets(self):
        # Рамка для ввода и выбора валют
        frame_top = ttk.LabelFrame(self.root, text="Конвертация", padding=10)
        frame_top.pack(fill="x", padx=10, pady=10)

        # Сумма
        ttk.Label(frame_top, text="Сумма:").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        self.amount_entry = ttk.Entry(frame_top, width=15)
        self.amount_entry.grid(row=0, column=1, padx=5, pady=5, sticky="w")

        # Валюта "Из"
        ttk.Label(frame_top, text="Из валюты:").grid(row=1, column=0, padx=5, pady=5, sticky="e")
        self.from_currency = ttk.Combobox(frame_top, values=CURRENCIES, width=10, state="readonly")
        self.from_currency.set("USD")
        self.from_currency.grid(row=1, column=1, padx=5, pady=5, sticky="w")

        # Валюта "В"
        ttk.Label(frame_top, text="В валюту:").grid(row=2, column=0, padx=5, pady=5, sticky="e")
        self.to_currency = ttk.Combobox(frame_top, values=CURRENCIES, width=10, state="readonly")
        self.to_currency.set("EUR")
        self.to_currency.grid(row=2, column=1, padx=5, pady=5, sticky="w")

        # Кнопка конвертации
        self.convert_btn = ttk.Button(frame_top, text="Конвертировать", command=self.convert_async)
        self.convert_btn.grid(row=3, column=0, columnspan=2, pady=10)

        # Метка результата
        self.result_label = ttk.Label(frame_top, text="Результат: --", font=("Arial", 10, "bold"))
        self.result_label.grid(row=4, column=0, columnspan=2, pady=5)

        # Рамка для истории
        frame_history = ttk.LabelFrame(self.root, text="История конвертаций", padding=10)
        frame_history.pack(fill="both", expand=True, padx=10, pady=10)

        # Таблица истории (Treeview)
        columns = ("datetime", "amount", "from_curr", "to_curr", "result")
        self.history_table = ttk.Treeview(frame_history, columns=columns, show="headings", height=12)

        self.history_table.heading("datetime", text="Дата/Время")
        self.history_table.heading("amount", text="Сумма")
        self.history_table.heading("from_curr", text="Из")
        self.history_table.heading("to_curr", text="В")
        self.history_table.heading("result", text="Результат")

        self.history_table.column("datetime", width=140)
        self.history_table.column("amount", width=80)
        self.history_table.column("from_curr", width=50)
        self.history_table.column("to_curr", width=50)
        self.history_table.column("result", width=120)

        scrollbar = ttk.Scrollbar(frame_history, orient="vertical", command=self.history_table.yview)
        self.history_table.configure(yscrollcommand=scrollbar.set)
        self.history_table.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Кнопка очистки истории
        btn_frame = ttk.Frame(frame_history)
        btn_frame.pack(side="bottom", fill="x", pady=5)
        clear_btn = ttk.Button(btn_frame, text="Очистить историю", command=self.clear_history)
        clear_btn.pack(side="right")

    def convert_async(self):
        """Запуск конвертации в отдельном потоке, чтобы не блокировать GUI."""
        # Блокируем кнопку на время запроса
        self.convert_btn.config(state="disabled", text="Загрузка...")
        Thread(target=self.convert, daemon=True).start()

    def convert(self):
        """Выполняет конвертацию через API и обновляет интерфейс."""
        try:
            # Проверка ввода суммы
            amount_str = self.amount_entry.get().strip()
            if not amount_str:
                self.show_error("Введите сумму.")
                return

            try:
                amount = float(amount_str)
                if amount <= 0:
                    self.show_error("Сумма должна быть положительным числом.")
                    return
            except ValueError:
                self.show_error("Сумма должна быть числом.")
                return

            from_curr = self.from_currency.get()
            to_curr = self.to_currency.get()

            # Запрос к API exchangerate.host
            url = f"https://api.exchangerate.host/convert?from={from_curr}&to={to_curr}&amount={amount}"
            response = requests.get(url, timeout=10)
            data = response.json()

            if response.status_code == 200 and data.get("success"):
                result = data["result"]
                # Округляем результат до 4 знаков после запятой
                result_rounded = round(result, 4)
                self.root.after(0, self.update_result, f"Результат: {result_rounded} {to_curr}")

                # Сохраняем историю
                history_entry = {
                    "datetime": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "amount": amount,
                    "from_curr": from_curr,
                    "to_curr": to_curr,
                    "result": result_rounded
                }
                self.history.append(history_entry)
                self.save_history()
                self.root.after(0, self.update_history_table)
            else:
                error_msg = data.get("error", {}).get("info", "Неизвестная ошибка")
                self.root.after(0, self.show_error, f"Ошибка API: {error_msg}")

        except requests.exceptions.RequestException as e:
            self.root.after(0, self.show_error, f"Ошибка сети: {e}")
        except Exception as e:
            self.root.after(0, self.show_error, f"Произошла ошибка: {e}")
        finally:
            self.root.after(0, lambda: self.convert_btn.config(state="normal", text="Конвертировать"))

    def update_result(self, text):
        self.result_label.config(text=text)

    def show_error(self, message):
        messagebox.showerror("Ошибка", message)

    def update_history_table(self):
        """Обновляет отображение таблицы истории."""
        for row in self.history_table.get_children():
            self.history_table.delete(row)

        for entry in reversed(self.history):  # последние конвертации сверху
            self.history_table.insert("", "end", values=(
                entry["datetime"],
                entry["amount"],
                entry["from_curr"],
                entry["to_curr"],
                entry["result"]
            ))

    def save_history(self):
        """Сохраняет историю в JSON файл."""
        try:
            with open(self.history_file, "w", encoding="utf-8") as f:
                json.dump(self.history, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Не удалось сохранить историю: {e}")

    def load_history(self):
        """Загружает историю из JSON файла."""
        try:
            with open(self.history_file, "r", encoding="utf-8") as f:
                self.history = json.load(f)
        except FileNotFoundError:
            self.history = []
        except Exception as e:
            print(f"Не удалось загрузить историю: {e}")
            self.history = []

    def clear_history(self):
        """Очищает историю (и файл, и таблицу)."""
        if messagebox.askyesno("Подтверждение", "Вы уверены, что хотите очистить всю историю?"):
            self.history = []
            self.save_history()
            self.update_history_table()

if __name__ == "__main__":
    root = tk.Tk()
    app = CurrencyConverter(root)
    root.mainloop()
