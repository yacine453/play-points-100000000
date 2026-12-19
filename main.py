import json
import os
from datetime import datetime

from kivy.app import App
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

Window.clearcolor = (0.07, 0.09, 0.13, 1)


class PointsTrackerApp(App):
    """A local tracker. It does not collect Google cookies or call private endpoints."""

    def build(self):
        self.title = "Play Points Tracker"
        self.data_path = os.path.join(self.user_data_dir, "accounts.json")
        self.accounts = self.load_accounts()

        root = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))

        header = Label(
            text="Play Points Tracker",
            font_size="22sp",
            bold=True,
            size_hint_y=None,
            height=dp(46),
            color=(0.38, 0.65, 1, 1),
        )
        root.add_widget(header)

        top = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(10))
        add_btn = Button(text="+ Add account", background_normal="",
                         background_color=(0.15, 0.55, 0.95, 1))
        add_btn.bind(on_release=self.open_add_popup)
        all_btn = Button(text="Mark all claimed", background_normal="",
                         background_color=(0.13, 0.62, 0.38, 1))
        all_btn.bind(on_release=self.mark_all_claimed)
        top.add_widget(add_btn)
        top.add_widget(all_btn)
        root.add_widget(top)

        scroll = ScrollView()
        self.rows = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(8))
        self.rows.bind(minimum_height=self.rows.setter("height"))
        scroll.add_widget(self.rows)
        root.add_widget(scroll)

        self.status = Label(
            text="Add an account alias to start tracking.",
            size_hint_y=None,
            height=dp(72),
            color=(0.85, 0.9, 0.95, 1),
            halign="center",
            valign="middle",
        )
        self.status.bind(size=self.status.setter("text_size"))
        root.add_widget(self.status)

        self.refresh_list()
        return root

    def load_accounts(self):
        try:
            with open(self.data_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError, TypeError):
            return {}

    def save_accounts(self):
        os.makedirs(os.path.dirname(self.data_path), exist_ok=True)
        temp_path = self.data_path + ".tmp"
        with open(temp_path, "w", encoding="utf-8") as f:
            json.dump(self.accounts, f, ensure_ascii=False, indent=2)
        os.replace(temp_path, self.data_path)

    def refresh_list(self):
        self.rows.clear_widgets()
        if not self.accounts:
            self.rows.add_widget(Label(
                text="No accounts saved yet.",
                size_hint_y=None, height=dp(60),
                color=(0.65, 0.7, 0.8, 1)
            ))
            return

        for alias, info in list(self.accounts.items()):
            row = BoxLayout(size_hint_y=None, height=dp(58), spacing=dp(6))
            claimed = bool(info.get("claimed", False))
            state = "Claimed" if claimed else "Not marked"
            label = Label(
                text=f"{alias}\n{state}",
                size_hint_x=0.55,
                color=(1, 1, 1, 1),
                halign="left", valign="middle",
            )
            label.bind(size=label.setter("text_size"))

            mark = Button(
                text="Undo" if claimed else "Mark claimed",
                size_hint_x=0.29,
                background_normal="",
                background_color=(0.35, 0.45, 0.6, 1) if claimed else (0.13, 0.62, 0.38, 1),
                font_size="12sp",
            )
            mark.bind(on_release=lambda _btn, name=alias: self.toggle_claimed(name))

            delete = Button(
                text="Delete", size_hint_x=0.16,
                background_normal="", background_color=(0.78, 0.22, 0.22, 1),
                font_size="12sp",
            )
            delete.bind(on_release=lambda _btn, name=alias: self.delete_account(name))
            row.add_widget(label)
            row.add_widget(mark)
            row.add_widget(delete)
            self.rows.add_widget(row)

    def open_add_popup(self, *_):
        content = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
        alias_input = TextInput(
            hint_text="Account alias (example: Main)",
            multiline=False, size_hint_y=None, height=dp(48)
        )
        buttons = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(8))
        save = Button(text="Save", background_normal="",
                      background_color=(0.13, 0.62, 0.38, 1))
        cancel = Button(text="Cancel", background_normal="",
                        background_color=(0.4, 0.4, 0.45, 1))
        buttons.add_widget(save)
        buttons.add_widget(cancel)
        content.add_widget(alias_input)
        content.add_widget(buttons)

        popup = Popup(title="Add account alias", content=content,
                      size_hint=(0.9, 0.34), auto_dismiss=False)

        def do_save(_):
            alias = alias_input.text.strip()
            if not alias:
                self.set_status("Enter an account alias.")
                return
            if alias in self.accounts:
                self.set_status("That alias already exists.")
                return
            self.accounts[alias] = {"claimed": False, "updated": ""}
            self.save_accounts()
            self.refresh_list()
            self.set_status(f"Added: {alias}")
            popup.dismiss()

        save.bind(on_release=do_save)
        cancel.bind(on_release=popup.dismiss)
        popup.open()

    def toggle_claimed(self, alias):
        if alias not in self.accounts:
            return
        new_value = not bool(self.accounts[alias].get("claimed", False))
        self.accounts[alias]["claimed"] = new_value
        self.accounts[alias]["updated"] = datetime.now().isoformat(timespec="minutes")
        self.save_accounts()
        self.refresh_list()
        self.set_status(f"{alias}: {'marked claimed' if new_value else 'mark removed'}.")

    def mark_all_claimed(self, *_):
        if not self.accounts:
            self.set_status("No accounts to update.")
            return
        now = datetime.now().isoformat(timespec="minutes")
        for info in self.accounts.values():
            info["claimed"] = True
            info["updated"] = now
        self.save_accounts()
        self.refresh_list()
        self.set_status("All accounts marked as claimed. This is a manual tracker.")

    def delete_account(self, alias):
        self.accounts.pop(alias, None)
        self.save_accounts()
        self.refresh_list()
        self.set_status(f"Deleted: {alias}")

    def set_status(self, message):
        self.status.text = message


if __name__ == "__main__":
    PointsTrackerApp().run()
