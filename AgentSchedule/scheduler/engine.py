import re
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.date import DateTrigger
from datetime import datetime, time
import config
from scheduler.excel_reader import read_schedule
from logger import info, error as error_log


class ScheduleEngine:
    def __init__(self, bot=None):
        self.scheduler = AsyncIOScheduler()
        self.bot = bot
        self.jobs = {}

    async def load_schedules(self):
        self._clear_jobs()
        schedules = read_schedule()
        for s in schedules:
            try:
                await self._schedule_job(s)
            except Exception as e:
                print(f"Loi schedule '{s['name']}': {e}")
        if self.scheduler.running:
            print(f"Da load {len(schedules)} lich trinh")

    async def _schedule_job(self, entry):
        job_id = entry["name"]
        trigger_type = entry["trigger_type"]
        trigger_value = entry["trigger_value"]
        days = entry.get("days", "*")
        task_type = entry["task_type"]
        task_config = entry["task_config"]

        if trigger_type == "interval":
            minutes = int(re.search(r'\d+', str(trigger_value)).group())
            trigger = IntervalTrigger(minutes=minutes)
        elif trigger_type == "cron":
            trigger = CronTrigger.from_crontab(trigger_value)
        elif trigger_type == "date":
            dt = datetime.fromisoformat(trigger_value)
            trigger = DateTrigger(run_date=dt)
        elif trigger_type == "daily":
            h, m = map(int, str(trigger_value).split(":"))
            day_of_week = self._parse_days(days)
            if day_of_week:
                trigger = CronTrigger(hour=h, minute=m, day_of_week=day_of_week)
            else:
                trigger = CronTrigger(hour=h, minute=m)
        elif trigger_type == "weekly":
            h, m = map(int, str(trigger_value).split(":"))
            day_of_week = self._parse_days(days)
            trigger = CronTrigger(hour=h, minute=m, day_of_week=day_of_week or "mon-sun")
        elif trigger_type == "monthly":
            parts = str(trigger_value).split(":")
            h, m = int(parts[0]), int(parts[1])
            day = int(days) if days != "*" else 1
            trigger = CronTrigger(day=day, hour=h, minute=m)
        else:
            h, m = 8, 0
            if ":" in str(trigger_value):
                h, m = map(int, str(trigger_value).split(":"))
            trigger = CronTrigger(hour=h, minute=m)

        self.scheduler.add_job(
            self._execute_job,
            trigger,
            args=[entry],
            id=job_id,
            replace_existing=True,
            misfire_grace_time=60,
        )
        self.jobs[job_id] = entry

    def _parse_days(self, days_str):
        if not days_str or days_str.strip() == "*":
            return None
        parts = re.split(r'[, ]+', str(days_str).strip())
        day_map = []
        for p in parts:
            p = p.strip()
            if "-" in p:
                a, b = p.split("-", 1)
                if a.isdigit() and b.isdigit():
                    for n in range(int(a), int(b) + 1):
                        day_map.append(self._day_num_to_name(n))
            elif p.isdigit():
                day_map.append(self._day_num_to_name(int(p)))
        return ",".join(day_map) if day_map else None

    def _day_num_to_name(self, n):
        if n == 8:
            return "sun"
        return ["mon", "tue", "wed", "thu", "fri", "sat", "sun"][n - 2]

    def _clear_jobs(self):
        for job_id in list(self.jobs.keys()):
            try:
                self.scheduler.remove_job(job_id)
            except Exception:
                pass
        self.jobs.clear()

    async def _execute_job(self, entry):
        task_type = entry["task_type"]
        task_config = entry["task_config"]

        if task_type == "send_message":
            text = task_config.get("text", f"Task: {entry['name']}")
            if self.bot:
                from config import TELEGRAM_BOT_TOKEN
                if TELEGRAM_BOT_TOKEN:
                    try:
                        from telegram.bot import bot as tg_bot
                        if tg_bot:
                            chat_id = entry.get("chat_id") or config.DEFAULT_CHAT_ID
                            if not chat_id:
                                print(f"Skip send_message '{entry['name']}': no chat_id")
                                return
                            await tg_bot.send_message(
                                chat_id=chat_id,
                                text=f"{entry['name']}\n{text}",
                                parse_mode=None
                            )
                    except Exception as e:
                        error_log("SCHEDULE", f"{entry['name']}: {e}")

        elif task_type == "run_script":
            script_path = task_config.get("path", "")
            import subprocess
            import sys
            try:
                result = subprocess.run(
                    [sys.executable, script_path],
                    capture_output=True, text=True, timeout=30
                )
                output = result.stdout or result.stderr or "(no output)"
            except Exception as e:
                output = f"Loi: {e}"

            if self.bot and output:
                from telegram.bot import bot as tg_bot
                if tg_bot:
                    chat_id = entry.get("chat_id") or config.DEFAULT_CHAT_ID
                    if not chat_id:
                        print(f"Skip run_script '{entry['name']}': no chat_id")
                        return
                    await tg_bot.send_message(
                        chat_id=chat_id,
                        text=f"{entry['name']}\n{output[:1500]}",
                        parse_mode=None
                    )

    async def start(self):
        await self.load_schedules()
        self.scheduler.start()

    async def stop(self):
        self.scheduler.shutdown()

    async def reload(self):
        if self.scheduler.running:
            await self.load_schedules()
