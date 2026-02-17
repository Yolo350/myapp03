# 先加2行系统导入（最顶部）
import sys
import os
from kivy.utils import get_color_from_hex, platform
from kivy.resources import resource_add_path
# 打包后资源路径适配（加在字体注册前）
if hasattr(sys, '_MEIPASS'):
    resource_add_path(sys._MEIPASS)
elif platform == "android":
    try:
        from android.storage import app_storage_path
        app_path = app_storage_path()
        resource_add_path(app_path)
        resource_add_path("/sdcard/")
    except:
        pass
from kivy.core.text import LabelBase,DEFAULT_FONT
try:
    LabelBase.register(DEFAULT_FONT, 'msyh.ttc')
except:
    pass
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.togglebutton import ToggleButton
from kivy.uix.popup import Popup
from kivy.core.window import Window
from kivy.metrics import sp
from kivy.clock import Clock
from datetime import datetime, timedelta
if platform == "android":
    try:
        from jnius import autoclass, PythonJavaClass, java_method
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Intent = autoclass("android.content.Intent")
        IntentFilter = autoclass("android.content.IntentFilter")
        Context = autoclass("android.content.Context")
    except Exception as e:
        pass

# 设置窗口适配手机（打包后自动适配，电脑运行时方便预览）
if platform in ("win", "linux", "macosx"):
    Window.size = (360, 640)
# 全局存储配置：选中的APP、保存的好友昵称
app_config = {"selected_app": "抖音", "single_friend": "", "multi_friends": ["", "", "", "", ""], "message_content": ""}
APP_PACKAGES = {"抖音": "com.ss.android.ugc.aweme", "抖音极速版": "com.ss.android.ugc.aweme.lite"}
DEFAULT_KEYWORDS = {"message_tab": "消息", "search": "搜索", "send": "发送"}
# 弹窗提示组件（带确认按钮）
def show_popup(title, content):
    # 创建弹窗内容布局
    popup_content = BoxLayout(orientation="vertical", spacing=10, padding=10)
    popup_content.add_widget(Label(text=content, font_size=sp(20)))
    # 确认按钮
    confirm_btn = Button(text="确认", size_hint=(1, 0.4), font_size=sp(18), background_normal="",
         background_down="", background_color=get_color_from_hex("#666666"))
    popup_content.add_widget(confirm_btn)

    # 创建弹窗
    popup = Popup(
        title=title,
        content=popup_content,
        size_hint=(0.7, 0.3),
        auto_dismiss=False  # 必须点击按钮才能关闭
    )
    # 绑定按钮关闭弹窗
    confirm_btn.bind(on_press=popup.dismiss)
    popup.open()

def show_confirm_popup(title, content, on_confirm):
    popup_content = BoxLayout(orientation="vertical", spacing=10, padding=10)
    popup_content.add_widget(Label(text=content, font_size=sp(18)))
    btn_box = BoxLayout(orientation="horizontal", spacing=10, size_hint=(1, 0.5))
    cancel_btn = Button(text="取消", font_size=sp(18), background_normal="", background_down="", background_color=get_color_from_hex("#666666"))
    confirm_btn = Button(text="好的", font_size=sp(18), background_normal="", background_down="", background_color=get_color_from_hex("#4d8bfd"))
    btn_box.add_widget(cancel_btn)
    btn_box.add_widget(confirm_btn)
    popup_content.add_widget(btn_box)
    popup = Popup(title=title, content=popup_content, size_hint=(0.8, 0.35), auto_dismiss=False)
    cancel_btn.bind(on_press=popup.dismiss)
    def _confirm(_):
        popup.dismiss()
        on_confirm()
    confirm_btn.bind(on_press=_confirm)
    popup.open()

def show_wait_popup(title, content):
    popup_content = BoxLayout(orientation="vertical", spacing=10, padding=10)
    popup_content.add_widget(Label(text=content, font_size=sp(18)))
    popup = Popup(title=title, content=popup_content, size_hint=(0.75, 0.3), auto_dismiss=False)
    popup.open()
    return popup


# 主UI布局
class SparkAppUI(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.padding = 15
        self.spacing = 10
        self.single_schedule_event = None
        self.single_countdown_event = None
        self.single_next_run_at = None
        self.single_repeat_days = None
        self.multi_schedule_event = None
        self.multi_countdown_event = None
        self.multi_next_run_at = None
        self.multi_repeat_days = None
        self.current_waiting_popup = None
        self.automation_timeout_event = None
        self.accessibility_status_label = None
        if platform == "android":
            try:
                self.android_context = PythonActivity.mActivity.getApplicationContext()
                self.result_receiver = self._create_result_receiver()
                intent_filter = IntentFilter()
                intent_filter.addAction("SPARK_RESULT")
                self.android_context.registerReceiver(self.result_receiver, intent_filter)
            except Exception as e:
                pass
        self._build_accessibility_status()
        self._build_app_select()  # 1. 构建APP选择区
        self._build_message_input()
        self._build_keyword_config()
        self._build_single_spark()  # 2. 构建单好友续火花区
        self._build_multi_spark()  # 3. 构建多好友续火花区

    def _build_accessibility_status(self):
        status_box = BoxLayout(orientation="vertical", spacing=5, size_hint=(1, None), height=250)
        status_box.add_widget(Label(text="【无障碍服务状态】", bold=True, font_size=sp(18)))
        self.accessibility_status_label = Label(text="", font_size=sp(12), text_size=(None, None), size_hint_y=None, height=150)
        status_box.add_widget(self.accessibility_status_label)
        check_btn = Button(text="检测无障碍服务", size_hint=(1, 0.4), font_size=sp(16), background_normal="",
                          background_down="", background_color=get_color_from_hex("#4d8bfd"))
        check_btn.bind(on_press=self._check_accessibility_service)
        open_btn = Button(text="跳转到无障碍设置", size_hint=(1, 0.4), font_size=sp(16), background_normal="",
                         background_down="", background_color=get_color_from_hex("#666666"))
        open_btn.bind(on_press=self._open_accessibility_settings)
        btn_box = BoxLayout(orientation="horizontal", spacing=10)
        btn_box.add_widget(check_btn)
        btn_box.add_widget(open_btn)
        status_box.add_widget(btn_box)
        self.add_widget(status_box)
        if platform == "android":
            Clock.schedule_once(lambda dt: self._check_accessibility_service(None), 0.5)

    def _check_accessibility_service(self, instance):
        if platform != "android":
            self.accessibility_status_label.text = "当前不是安卓系统"
            self.accessibility_status_label.color = get_color_from_hex("#ff9500")
            return
        try:
            SettingsSecure = autoclass("android.provider.Settings$Secure")
            cr = self.android_context.getContentResolver()
            enabled_services = SettingsSecure.getString(cr, SettingsSecure.ENABLED_ACCESSIBILITY_SERVICES)
            status_text = "当前已启用的服务列表:\n"
            if enabled_services:
                status_text += enabled_services.replace(":", "\n")
            else:
                status_text += "无"
            self.accessibility_status_label.text = status_text
            self.accessibility_status_label.color = get_color_from_hex("#000000")
            my_service_name = "org.example.sparkapp/org.example.sparkapp.SparkAccessibilityService"
            if enabled_services and my_service_name in enabled_services:
                self.accessibility_status_label.text = "✅ 无障碍服务已开启\n" + status_text
                self.accessibility_status_label.color = get_color_from_hex("#4cd964")
            else:
                self.accessibility_status_label.text = "❌ 无障碍服务未开启，请在设置中开启\n" + status_text
                self.accessibility_status_label.color = get_color_from_hex("#ff3b30")
        except Exception as e:
            self.accessibility_status_label.text = f"检测失败: {str(e)}"
            self.accessibility_status_label.color = get_color_from_hex("#ff9500")

    def _open_accessibility_settings(self, instance):
        if platform != "android":
            show_popup("提示", "仅安卓端支持")
            return
        try:
            Settings = autoclass("android.provider.Settings")
            Intent = autoclass("android.content.Intent")
            intent = Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            PythonActivity.mActivity.startActivity(intent)
        except Exception as e:
            show_popup("提示", f"打开失败: {str(e)}")

    # 1. 选择APP：抖音/抖音极速版（单选）
    def _build_app_select(self):
        app_box = BoxLayout(orientation="horizontal", spacing=10, size_hint=(1, 0.1))
        app_box.add_widget(Label(text="选择APP："))
        # 抖音单选按钮
        self.douyin_btn = ToggleButton(text="抖音", group="app", state="down", on_press=self.select_app)
        # 抖音极速版单选按钮
        self.douyin_speed_btn = ToggleButton(text="抖音极速版", group="app", on_press=self.select_app)
        app_box.add_widget(self.douyin_btn)
        app_box.add_widget(self.douyin_speed_btn)
        self.add_widget(app_box)

    # 切换选中的APP
    def select_app(self, instance):
        app_config["selected_app"] = instance.text

    def _build_message_input(self):
        message_box = BoxLayout(orientation="vertical", spacing=8, size_hint=(1, 0.16))
        message_box.add_widget(Label(text="发送消息内容："))
        self.message_input = TextInput(hint_text="输入要发送的消息内容", multiline=True)
        message_box.add_widget(self.message_input)
        self.add_widget(message_box)

    def _build_keyword_config(self):
        keyword_box = BoxLayout(orientation="vertical", spacing=6, size_hint=(1, 0.16))
        keyword_box.add_widget(Label(text="控件匹配关键字（多个用逗号分隔）："))
        self.message_tab_keyword_input = TextInput(hint_text="消息入口关键词，例如：消息,私信", multiline=False)
        self.search_keyword_input = TextInput(hint_text="搜索关键词，例如：搜索,放大镜", multiline=False)
        self.send_keyword_input = TextInput(hint_text="发送关键词，例如：发送,Send", multiline=False)
        keyword_box.add_widget(self.message_tab_keyword_input)
        keyword_box.add_widget(self.search_keyword_input)
        keyword_box.add_widget(self.send_keyword_input)
        self.add_widget(keyword_box)

    # 2. 单好友续火花模块
    def _build_single_spark(self):
        single_box = BoxLayout(orientation="vertical", spacing=8, size_hint=(1, 0.22))
        single_box.add_widget(Label(text="【单好友续火花】", bold=True))
        # 好友昵称输入框
        self.single_friend_input = TextInput(hint_text="输入好友昵称", multiline=False)
        single_box.add_widget(self.single_friend_input)
        # 按钮区：保存+一键续火花
        single_btn_box = BoxLayout(orientation="horizontal", spacing=10)
        self.single_schedule_btn = Button(text="定时续火花", on_press=self.on_single_schedule)
        self.single_one_click_btn = Button(text="一键续火花", on_press=self.on_single_one_click)
        single_btn_box.add_widget(self.single_schedule_btn)
        single_btn_box.add_widget(self.single_one_click_btn)
        single_box.add_widget(single_btn_box)
        self.single_countdown_label = Label(text="")
        single_box.add_widget(self.single_countdown_label)
        self.add_widget(single_box)

    # 保存/修改单好友昵称
    def save_single_friend(self, instance):
        name = self.single_friend_input.text.strip()
        if not name:
            show_popup("提示", "昵称不能为空！")
            return
        app_config["single_friend"] = name
        show_popup("成功", "昵称已保存！")

    # 3. 多好友续火花模块（最多5名）
    def _build_multi_spark(self):
        multi_box = BoxLayout(orientation="vertical", spacing=8, size_hint=(1, 0.36))
        multi_box.add_widget(Label(text="【多好友续火花（最多5名）】", bold=True))
        # 5个好友昵称输入框，存到列表方便管理
        self.multi_inputs = []
        for i in range(5):
            input_box = TextInput(hint_text=f"好友昵称{i + 1}", multiline=False)
            self.multi_inputs.append(input_box)
            multi_box.add_widget(input_box)
        # 按钮区：保存+一键续火花
        multi_btn_box = BoxLayout(orientation="horizontal", spacing=10)
        self.multi_schedule_btn = Button(text="定时续火花", on_press=self.on_multi_schedule)
        self.multi_one_click_btn = Button(text="一键续火花", on_press=self.on_multi_one_click)
        multi_btn_box.add_widget(self.multi_schedule_btn)
        multi_btn_box.add_widget(self.multi_one_click_btn)
        multi_box.add_widget(multi_btn_box)
        self.multi_countdown_label = Label(text="")
        multi_box.add_widget(self.multi_countdown_label)
        self.add_widget(multi_box)

    # 保存/修改多好友昵称
    def save_multi_friends(self, instance):
        friend_list = [input.text.strip() for input in self.multi_inputs]
        # 至少填1个昵称才保存
        if not any(friend_list):
            show_popup("提示", "至少填写1个好友昵称！")
            return
        app_config["multi_friends"] = friend_list
        show_popup("成功", "所有昵称已保存！")

    def _get_message_content(self):
        msg = self.message_input.text.strip()
        if not msg:
            show_popup("提示", "请输入要发送的消息内容！")
            return None
        app_config["message_content"] = msg
        return msg

    def _get_single_friend(self):
        name = self.single_friend_input.text.strip()
        if not name:
            show_popup("提示", "请输入好友昵称！")
            return None
        return name

    def _get_multi_friends(self):
        friends = [input.text.strip() for input in self.multi_inputs if input.text.strip()]
        if not friends:
            show_popup("提示", "至少填写1个好友昵称！")
            return None
        return friends

    def on_single_one_click(self, instance):
        msg = self._get_message_content()
        if not msg:
            return
        name = self._get_single_friend()
        if not name:
            return
        self.current_waiting_popup = show_wait_popup("提示", "正在续火花中，请稍等")
        Clock.schedule_once(lambda dt: self._execute_single_send(name, msg), 0.1)

    def on_multi_one_click(self, instance):
        msg = self._get_message_content()
        if not msg:
            return
        friends = self._get_multi_friends()
        if not friends:
            return
        self.current_waiting_popup = show_wait_popup("提示", "正在续火花中，请稍等")
        Clock.schedule_once(lambda dt: self._execute_multi_send(friends, msg), 0.1)

    def _execute_single_send(self, name, msg):
        self._start_automation([name], msg)

    def _execute_multi_send(self, friends, msg):
        self._start_automation(friends, msg)

    def on_single_schedule(self, instance):
        if self.single_schedule_event:
            self._cancel_single_schedule()
            return
        def _confirm():
            self._open_schedule_popup(is_single=True)
        show_confirm_popup("提示", "执行定时续火花前，务必先执行一次一键续火花，防止出现错误", _confirm)

    def on_multi_schedule(self, instance):
        if self.multi_schedule_event:
            self._cancel_multi_schedule()
            return
        def _confirm():
            self._open_schedule_popup(is_single=False)
        show_confirm_popup("提示", "执行定时续火花前，务必先执行一次一键续火花，防止出现错误", _confirm)

    def _open_schedule_popup(self, is_single):
        popup_content = BoxLayout(orientation="vertical", spacing=10, padding=10)
        popup_content.add_widget(Label(text="请选择时间（HH:MM）和重复天数", font_size=sp(18)))
        time_input = TextInput(hint_text="例如 21:30", multiline=False)
        repeat_input = TextInput(hint_text="每几天执行一次（如 1）", multiline=False)
        popup_content.add_widget(time_input)
        popup_content.add_widget(repeat_input)
        btn_box = BoxLayout(orientation="horizontal", spacing=10, size_hint=(1, 0.5))
        cancel_btn = Button(text="取消", font_size=sp(18), background_normal="", background_down="", background_color=get_color_from_hex("#666666"))
        confirm_btn = Button(text="确定", font_size=sp(18), background_normal="", background_down="", background_color=get_color_from_hex("#4d8bfd"))
        btn_box.add_widget(cancel_btn)
        btn_box.add_widget(confirm_btn)
        popup_content.add_widget(btn_box)
        popup = Popup(title="定时续火花", content=popup_content, size_hint=(0.85, 0.45), auto_dismiss=False)
        cancel_btn.bind(on_press=popup.dismiss)
        def _confirm(_):
            popup.dismiss()
            self._apply_schedule(time_input.text.strip(), repeat_input.text.strip(), is_single)
        confirm_btn.bind(on_press=_confirm)
        popup.open()

    def _apply_schedule(self, time_text, repeat_text, is_single):
        msg = self._get_message_content()
        if not msg:
            return
        if is_single:
            name = self._get_single_friend()
            if not name:
                return
        else:
            friends = self._get_multi_friends()
            if not friends:
                return
        try:
            hour, minute = time_text.split(":")
            hour = int(hour)
            minute = int(minute)
            if hour < 0 or hour > 23 or minute < 0 or minute > 59:
                raise ValueError()
        except Exception:
            show_popup("提示", "时间格式不正确，请输入 HH:MM")
            return
        try:
            repeat_days = int(repeat_text)
            if repeat_days <= 0:
                raise ValueError()
        except Exception:
            show_popup("提示", "重复天数请输入大于0的整数")
            return
        now = datetime.now()
        first_run = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if first_run <= now:
            first_run = first_run + timedelta(days=repeat_days)
        if is_single:
            self.single_repeat_days = repeat_days
            self.single_next_run_at = first_run
            self._schedule_single_run()
            self.single_schedule_btn.text = "取消定时"
            self._start_single_countdown()
        else:
            self.multi_repeat_days = repeat_days
            self.multi_next_run_at = first_run
            self._schedule_multi_run()
            self.multi_schedule_btn.text = "取消定时"
            self._start_multi_countdown()

    def _schedule_single_run(self):
        if self.single_schedule_event:
            self.single_schedule_event.cancel()
        delay = max(0, (self.single_next_run_at - datetime.now()).total_seconds())
        self.single_schedule_event = Clock.schedule_once(self._run_single_scheduled, delay)

    def _schedule_multi_run(self):
        if self.multi_schedule_event:
            self.multi_schedule_event.cancel()
        delay = max(0, (self.multi_next_run_at - datetime.now()).total_seconds())
        self.multi_schedule_event = Clock.schedule_once(self._run_multi_scheduled, delay)

    def _run_single_scheduled(self, dt):
        msg = self._get_message_content()
        name = self._get_single_friend()
        if msg and name:
            self.current_waiting_popup = show_wait_popup("提示", "正在续火花中，请稍等")
            Clock.schedule_once(lambda _dt: self._execute_single_send(name, msg), 0.1)
        self.single_next_run_at = self.single_next_run_at + timedelta(days=self.single_repeat_days)
        self._schedule_single_run()

    def _run_multi_scheduled(self, dt):
        msg = self._get_message_content()
        friends = self._get_multi_friends()
        if msg and friends:
            self.current_waiting_popup = show_wait_popup("提示", "正在续火花中，请稍等")
            Clock.schedule_once(lambda _dt: self._execute_multi_send(friends, msg), 0.1)
        self.multi_next_run_at = self.multi_next_run_at + timedelta(days=self.multi_repeat_days)
        self._schedule_multi_run()

    def _start_single_countdown(self):
        if self.single_countdown_event:
            self.single_countdown_event.cancel()
        self.single_countdown_event = Clock.schedule_interval(lambda dt: self._update_countdown(True), 1)
        self._update_countdown(True)

    def _start_multi_countdown(self):
        if self.multi_countdown_event:
            self.multi_countdown_event.cancel()
        self.multi_countdown_event = Clock.schedule_interval(lambda dt: self._update_countdown(False), 1)
        self._update_countdown(False)

    def _update_countdown(self, is_single):
        target = self.single_next_run_at if is_single else self.multi_next_run_at
        label = self.single_countdown_label if is_single else self.multi_countdown_label
        if not target:
            label.text = ""
            return
        delta = target - datetime.now()
        if delta.total_seconds() < 0:
            delta = timedelta(seconds=0)
        days = delta.days
        hours, rem = divmod(delta.seconds, 3600)
        minutes, seconds = divmod(rem, 60)
        if days > 0:
            label.text = f"距离下一次执行：{days}天 {hours:02d}:{minutes:02d}:{seconds:02d}"
        else:
            label.text = f"距离下一次执行：{hours:02d}:{minutes:02d}:{seconds:02d}"

    def _cancel_single_schedule(self):
        if self.single_schedule_event:
            self.single_schedule_event.cancel()
            self.single_schedule_event = None
        if self.single_countdown_event:
            self.single_countdown_event.cancel()
            self.single_countdown_event = None
        self.single_next_run_at = None
        self.single_repeat_days = None
        self.single_countdown_label.text = ""
        self.single_schedule_btn.text = "定时续火花"

    def _cancel_multi_schedule(self):
        if self.multi_schedule_event:
            self.multi_schedule_event.cancel()
            self.multi_schedule_event = None
        if self.multi_countdown_event:
            self.multi_countdown_event.cancel()
            self.multi_countdown_event = None
        self.multi_next_run_at = None
        self.multi_repeat_days = None
        self.multi_countdown_label.text = ""
        self.multi_schedule_btn.text = "定时续火花"

    def _start_automation(self, friends, msg):
        if platform != "android":
            if self.current_waiting_popup:
                self.current_waiting_popup.dismiss()
                self.current_waiting_popup = None
            show_popup("提示", "仅安卓端支持无障碍自动化")
            return
        pkg = APP_PACKAGES.get(app_config["selected_app"])
        if not pkg:
            if self.current_waiting_popup:
                self.current_waiting_popup.dismiss()
                self.current_waiting_popup = None
            show_popup("提示", "未识别的APP类型")
            return
        keyword_payload = self._build_keyword_payload()
        intent = Intent("SPARK_AUTOMATION")
        intent.putExtra("package", pkg)
        intent.putExtra("message", msg)
        intent.putExtra("friends", "||".join(friends))
        intent.putExtra("keywords", keyword_payload)
        self.android_context.sendBroadcast(intent)
        if self.automation_timeout_event:
            self.automation_timeout_event.cancel()
        self.automation_timeout_event = Clock.schedule_once(lambda dt: self._on_automation_timeout(), 25)

    def _on_automation_timeout(self):
        if self.current_waiting_popup:
            self.current_waiting_popup.dismiss()
            self.current_waiting_popup = None
        show_popup("提示", "续火花失败，请联系作者检查脚本")

    def _create_result_receiver(self):
        ui = self
        class _Receiver(PythonJavaClass):
            __javainterfaces__ = ["android/content/BroadcastReceiver"]
            __javacontext__ = "app"
            def __init__(self):
                super().__init__()
            @java_method("(Landroid/content/Context;Landroid/content/Intent;)V")
            def onReceive(self, context, intent):
                status = intent.getStringExtra("status")
                message = intent.getStringExtra("message")
                Clock.schedule_once(lambda dt: ui._on_automation_result(status, message), 0)
        return _Receiver()

    def _on_automation_result(self, status, message):
        if self.automation_timeout_event:
            self.automation_timeout_event.cancel()
            self.automation_timeout_event = None
        if self.current_waiting_popup:
            self.current_waiting_popup.dismiss()
            self.current_waiting_popup = None
        if status == "success":
            show_popup("成功", "已成功续火花")
        else:
            show_popup("提示", "续火花失败，请联系作者检查脚本")

    def _build_keyword_payload(self):
        message_keywords = self._split_keywords(self.message_tab_keyword_input.text.strip(), DEFAULT_KEYWORDS["message_tab"])
        search_keywords = self._split_keywords(self.search_keyword_input.text.strip(), DEFAULT_KEYWORDS["search"])
        send_keywords = self._split_keywords(self.send_keyword_input.text.strip(), DEFAULT_KEYWORDS["send"])
        return "message_tab=" + "|".join(message_keywords) + ";;search=" + "|".join(search_keywords) + ";;send=" + "|".join(send_keywords)

    def _split_keywords(self, raw_text, default_value):
        if not raw_text:
            return [default_value]
        items = [item.strip() for item in raw_text.replace("，", ",").split(",") if item.strip()]
        return items if items else [default_value]

# 启动APP
class SparkApp(App):
    def build(self):
        self.title = "抖音续火花工具"
        return SparkAppUI()


if __name__ == "__main__":
    SparkApp().run()
