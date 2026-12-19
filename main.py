import json
import os
import re
import threading
import urllib.parse
import requests

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

USER_AGENT = (
    "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/137.0.0.0 Mobile Safari/537.36"
)
ACCOUNTS_FILE = "accounts.json"

Window.clearcolor = (0.07, 0.09, 0.13, 1)


def load_accounts():
    if not os.path.exists(ACCOUNTS_FILE):
        return {}
    try:
        with open(ACCOUNTS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_accounts(accounts):
    with open(ACCOUNTS_FILE, "w", encoding="utf-8") as f:
        json.dump(accounts, f, ensure_ascii=False, indent=2)


def execute_claim(cookies):
    try:
        headers = {"Cookie": cookies, "User-Agent": USER_AGENT}
        resp = requests.get(
            "https://play.google.com/store/points/perks",
            headers=headers,
            timeout=20,
        )
        html = resp.text

        at_match = re.search(r'SNlM0e":"(.*?)"', html)
        if not at_match:
            return "Fail: Cookies expired or invalid."

        at_token = at_match.group(1)
        sid_match = re.search(r'f\.sid":(-?\d+)', html)
        f_sid = sid_match.group(1) if sid_match else "1234567890"
        prob_match = re.search(r"WEEKLY_REWARD_PROB_(\d+)", html)
        prob_num = prob_match.group(1) if prob_match else "3"
        auth_match = re.search(r"authuser-(\d+)", cookies)
        auth_user = auth_match.group(1) if auth_match else "0"

        claim_url = (
            f"https://play.google.com/_/PlayStoreUi/data/batchexecute"
            f"?rpcids=nTRzR&source-path=%2Fstore%2Fpoints%2Fperks"
            f"&f.sid={f_sid}&hl=ar&authuser={auth_user}"
            f"&soc-app=121&soc-platform=1&soc-device=2&rt=c"
        )

        f_req = (
            f'[[["nTRzR","[null,null,[\\"WEEKLY_REWARD_PROB_{prob_num}\\",'
            f'null,null,null,[\\"WEEKLY_REWARD_PROB_{prob_num}\\"]]]",null,"generic"]]]'
        )
        payload = (
            f"f.req={urllib.parse.quote(f_req, safe='')}"
            f"&at={urllib.parse.quote(at_token, safe='')}&"
        )

        post_headers = {
            "Cookie": cookies,
            "User-Agent": USER_AGENT,
            "Content-Type": "application/x-www-form-urlencoded;charset=utf-8",
            "X-Same-Domain": "1",
            "Origin": "https://play.google.com",
        }

        claim_resp = requests.post(
            claim_url, headers=post_headers, data=payload, timeout=20
        )
        claim_text = claim_resp.text

        if "ربحت" in claim_text or "ربِحت" in claim_text:
            points = "?"
            p_match = re.search(r"\+\s*(\d+)", claim_text)
            if p_match:
                points = p_match.group(1)
            else:
                fb_match = re.search(r"(\d+)\s*(?:نقطة|نقاط)", claim_text)
                if fb_match:
                    points = fb_match.group(1)
            return f"Success! Won (+{points}) points!"
        elif "متوفرة" in claim_text or "available" in claim_text:
            return "Already claimed this week."
        else:
            return "No reward available right now."

    except requests.RequestException as e:
        return f"Network error: {e}"
    except Exception as e:
        return f"Error: {e}"


class PointsClaimerApp(App):
    def build(self):
        self.title = "Play Points Claimer"
        self.accounts = load_accounts()

        root = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))

        # العنوان
        header = Label(
            text="Play Points Claimer",
            font_size="22sp",
            bold=True,
            size_hint_y=None,
            height=dp(44),
            color=(0.38, 0.65, 1, 1),
        )
        root.add_widget(header)

        # أزرار التحكم العلوية
        top_btns = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(10))

        add_btn = Button(
            text="+ Add Account",
            background_color=(0.15, 0.55, 0.95, 1),
            background_normal="",
            bold=True,
        )
        add_btn.bind(on_press=self.open_add_popup)

        claim_all_btn = Button(
            text="Claim All",
            background_color=(0.13, 0.72, 0.38, 1),
            background_normal="",
            bold=True,
        )
        claim_all_btn.bind(on_press=self.claim_all)

        top_btns.add_widget(add_btn)
        top_btns.add_widget(claim_all_btn)
        root.add_widget(top_btns)

        # قائمة الحسابات
        scroll = ScrollView(size_hint=(1, 1))
        self.list_layout = BoxLayout(
            orientation="vertical", size_hint_y=None, spacing=dp(8)
        )
        self.list_layout.bind(minimum_height=self.list_layout.setter("height"))
        scroll.add_widget(self.list_layout)
        root.add_widget(scroll)

        # سجل النتائج
        self.log_label = Label(
            text="Ready. Add an account to start.",
            size_hint_y=None,
            height=dp(90),
            color=(0.85, 0.9, 0.95, 1),
            halign="center",
            valign="middle",
        )
        self.log_label.bind(size=self.log_label.setter("text_size"))
        root.add_widget(self.log_label)

        self.refresh_list()
        return root

    def refresh_list(self):
        self.list_layout.clear_widgets()
        if not self.accounts:
            empty = Label(
                text="No accounts saved yet.",
                size_hint_y=None,
                height=dp(60),
                color=(0.6, 0.65, 0.75, 1),
            )
            self.list_layout.add_widget(empty)
            return

        for name in list(self.accounts.keys()):
            row = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(6))

            lbl = Label(
                text=name,
                size_hint_x=0.5,
                color=(1, 1, 1, 1),
                bold=True,
                halign="left",
                valign="middle",
            )
            lbl.bind(size=lbl.setter("text_size"))

            claim_btn = Button(
                text="Claim",
                size_hint_x=0.28,
                background_color=(0.13, 0.72, 0.38, 1),
                background_normal="",
            )
            claim_btn.bind(on_press=lambda inst, n=name: self.claim_single(n))

            del_btn = Button(
                text="Delete",
                size_hint_x=0.22,
                background_color=(0.85, 0.25, 0.25, 1),
                background_normal="",
            )
            del_btn.bind(on_press=lambda inst, n=name: self.delete_account(n))

            row.add_widget(lbl)
            row.add_widget(claim_btn)
            row.add_widget(del_btn)
            self.list_layout.add_widget(row)

    def open_add_popup(self, instance):
        content = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))

        name_input = TextInput(
            hint_text="Account Alias (e.g. Main US)",
            multiline=False,
            size_hint_y=None,
            height=dp(44),
        )
        cookie_input = TextInput(
            hint_text="Paste full Cookie here (must contain SID=)",
            multiline=True,
            size_hint_y=1,
        )

        btns = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(10))
        save_btn = Button(
            text="Save",
            background_color=(0.13, 0.72, 0.38, 1),
            background_normal="",
        )
        cancel_btn = Button(
            text="Cancel",
            background_color=(0.4, 0.4, 0.45, 1),
            background_normal="",
        )

        btns.add_widget(save_btn)
        btns.add_widget(cancel_btn)

        content.add_widget(name_input)
        content.add_widget(cookie_input)
        content.add_widget(btns)

        popup = Popup(
            title="Add New Account",
            content=content,
            size_hint=(0.92, 0.55),
        )

        def on_save(inst):
            name = name_input.text.strip()
            cookie = cookie_input.text.strip()
            if not name or "SID=" not in cookie:
                self.set_log("Error: Enter a valid alias and cookie containing SID=")
                return
            self.accounts[name] = cookie
            save_accounts(self.accounts)
            self.refresh_list()
            self.set_log(f"Saved account: {name}")
            popup.dismiss()

        save_btn.bind(on_press=on_save)
        cancel_btn.bind(on_press=popup.dismiss)
        popup.open()

    def delete_account(self, name):
        if name in self.accounts:
            del self.accounts[name]
            save_accounts(self.accounts)
            self.refresh_list()
            self.set_log(f"Deleted: {name}")

    def claim_single(self, name):
        cookie = self.accounts.get(name, "")
        self.set_log(f"Claiming for {name}...")
        threading.Thread(
            target=self._worker_single, args=(name, cookie), daemon=True
        ).start()

    def _worker_single(self, name, cookie):
        result = execute_claim(cookie)
        Clock.schedule_once(lambda dt: self.set_log(f"[{name}]\n{result}"))

    def claim_all(self, instance):
        if not self.accounts:
            self.set_log("No accounts to claim.")
            return
        self.set_log("Claiming for all accounts...")
        threading.Thread(target=self._worker_all, daemon=True).start()

    def _worker_all(self):
        results = []
        for name, cookie in list(self.accounts.items()):
            res = execute_claim(cookie)
            results.append(f"{name}: {res}")
        final_text = "\n".join(results)
        Clock.schedule_once(lambda dt: self.set_log(final_text))

    def set_log(self, text):
        self.log_label.text = text


if __name__ == "__main__":
    PointsClaimerApp().run()
