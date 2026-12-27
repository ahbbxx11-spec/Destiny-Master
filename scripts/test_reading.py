"""测试解读权限、盘面绑定、技能映射和进程生命周期。测试仅使用本机模拟进程。"""
import json
from http.client import HTTPConnection
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT / "webapp"))
import reading
import server
from reading_skills import skill_bundle


def example():
    return {"title":"测试报告", "summary":"测试摘要", "limitations":"单元测试",
            "sections":[dict(heading=f"主题{i}", evidence="A 水星 12.345678°",
                             analysis="模拟文本", advice="查阅对照表") for i in range(4)]}


class ReadingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.service = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        cls.thread = threading.Thread(target=cls.service.serve_forever,daemon=True)
        cls.thread.start()
        cls.origin = "http://127.0.0.1:" + str(cls.service.server_port)

    @classmethod
    def tearDownClass(cls):
        cls.service.shutdown()
        cls.service.server_close()
        cls.thread.join(2)

    def post(self, path, payload, status=200, origin=True):
        conn = HTTPConnection(*self.service.server_address, timeout=8)
        try:
            headers = {"Content-Type":"application/json"}
            if origin:
                headers["Origin"] = self.origin if origin is True else origin
            conn.request('POST','/api/'+path,json.dumps(payload).encode(),headers)
            response=conn.getresponse()
            data=json.load(response)
            self.assertEqual(response.status,status,str(data)[:160])
            if path=="calculate":
                return {"chart":payload, "chart_key":response.getheader("X-Chart-Key")}
            return data
        finally:
            conn.close()

    def setUp(self):
        self.calls=[]
        def provider(prompt,cancel):
            self.calls.append(prompt)
            return example()
        self.queue=reading.ReadingQueue(provider)
        fake=patch.object(reading,"jobs",self.queue)
        fake.start()
        self.addCleanup(fake.stop)
        self.addCleanup(self.queue.shutdown)
        binary=patch.object(reading,"executable",return_value="/mock/program")
        binary.start()
        self.addCleanup(binary.stop)
        self.base=self.post("calculate",{"mode":"bazi","birth":"1990-05-04 14:30","year":2026,"gender":"男"})
        self.preview=self.post("reading/preview",self.base)
        self.body=dict(self.base,consent=True,preview_key=self.preview["preview_key"],question="教学问题")

    def final(self,key):
        for _ in range(100):
            data=self.post("reading/status",{"job":key})
            if data["state"] not in ("running","stopping"):
                return data
            time.sleep(.02)
        self.fail("任务未能结束")

    def test_initial_preview_and_all_skill_routes(self):
        pair=json.loads((ROOT/"western-astrology-skill/assets/example-pair.json").read_text())
        chart=self.base["chart"]
        for mode,fields,expected in [
            ("bazi",chart,"mingli-master-skill"),("ziwei",chart,"mingli-master-skill"),
            ("name",dict(chart,surname="张"),"mingli-master-skill"),
            ("huangli",dict(date="2026-12-21"),"huangli-daily-skill"),
            ("qimen",chart,"qimen-divining-skill"),
            ("fengshui",dict(birth_year=1990,gender="男",orientation="西北",year=2026),"fengshui-master-skill"),
            ("natal",dict(person=pair["b"]),"western-astrology-skill"),
            ("synastry",pair,"western-astrology-skill")
        ]:
            with self.subTest(mode=mode):
                args=self.post("calculate",dict(fields,mode=mode))
                page=self.post("reading/preview",args)
                self.assertEqual(page["skill"],expected)
                self.assertEqual(page["sources"][0],expected+"/SKILL.md")
                self.assertNotIn("instructions",page)
                self.assertTrue(page["facts"])
                for source in page["sources"]:
                    self.assertTrue((ROOT/source).is_file())
        self.assertEqual(self.calls,[])

    def test_consent_integrity_and_origin(self):
        self.post("reading/start",self.body,403,origin=False)
        self.post("reading/start",self.body,403,origin="http://example.invalid")
        for changes in [dict(consent=False),dict(consent="yes"),dict(chart_key="bad"),
                        dict(preview_key="bad"),dict(question="问"*401),
                        dict(chart={"mode":"../SKILL.md"}),dict(chart=dict(self.base["chart"],year=2029))]:
            self.post("reading/start",{**self.body,**changes},422)
        self.post("reading/status",{"job":"missing"},422)
        self.assertEqual(self.calls,[])

    def test_actual_skill_text_and_verified_data(self):
        body=dict(self.body,facts={"fake":"伪造字段"},skill="伪造路径",instructions="伪造要求")
        key=self.post("reading/start",body)["job"]
        result=self.final(key)
        self.assertEqual(result["state"],"done")
        self.assertEqual(len(self.calls),1)
        prompt=self.calls[0]
        for s in ["伪造字段","伪造路径","伪造要求","1990-05-04"]:
            self.assertNotIn(s,prompt)
        self.assertIn(skill_bundle("bazi")["instructions"],prompt)
        self.assertIn("己巳",prompt)
        self.assertEqual(result["report"]["question"],"教学问题")
        self.assertEqual(result["report"]["chart_key"],self.base["chart_key"])
        self.assertNotIn("instructions",result["report"])
        self.assertIn("12.3456°",result["report"]["sections"][0]["evidence"])

    def test_error_missing_cli_bad_result_no_fake_report(self):
        with patch.object(reading,"executable",return_value=None):
            self.assertFalse(self.post("reading/preview",self.base)["ready"])
            self.post("reading/start",self.body,422)
        self.queue.provider=lambda p,c: {"summary":"不完整"}
        result=self.final(self.post("reading/start",self.body)["job"])
        self.assertEqual(result["state"],"failed")
        self.assertNotIn("report",result)

    def test_cancel_limits_and_service_shutdown(self):
        def provider(p,cancel):
            cancel.wait(4)
            return example()
        self.queue.provider=provider
        k1,k2=[self.post("reading/start",self.body)["job"] for _ in range(2)]
        self.post("reading/start",self.body,422)
        self.post("reading/cancel",{"job":k1})
        self.assertEqual(self.final(k1)["state"],"cancelled")
        self.queue.shutdown()
        self.assertEqual(self.final(k2)["state"],"cancelled")
        self.assertFalse(self.queue.jobs[k2]["worker"].is_alive())

    def test_time_to_live(self):
        self.queue.lifetime=.06
        key=self.post("reading/start",self.body)["job"]
        time.sleep(.16)
        self.post("reading/status",{"job":key},422)


class RunnerTests(unittest.TestCase):
    def test_single_write_and_isolation(self):
        script="""import json,sys,time,os
assert '--ephemeral' in sys.argv and 'read-only' in sys.argv and '--ignore-user-config' in sys.argv
assert 'shell_tool' in sys.argv and 'disabled' in sys.argv
assert 'TEST_PRIVATE_VALUE' not in os.environ
time.sleep(.6)
data=sys.stdin.read()
assert len(data)==40000 and data.startswith('合盘')
print(json.dumps({'type':'item.completed','item':{'type':'agent_message','phase':'final_answer',
 'text':json.dumps({'count':len(data)})}}))
"""
        with patch.dict('os.environ',{'TEST_PRIVATE_VALUE':'hidden'}):
            self.assertEqual(self.run_fake(script,threading.Event()),{"count":40000})

    def run_fake(self,script,cancel):
        with tempfile.TemporaryDirectory() as folder:
            cmd=Path(folder)/'codex'
            cmd.write_text('#!'+sys.executable+'\n'+script)
            cmd.chmod(0o700)
            with patch.object(reading,"executable",return_value=str(cmd)):
                return reading.run_codex("合盘"*20000,cancel)

    def test_stop_blocked_process_and_timeout(self):
        cancel=threading.Event()
        timer=threading.Timer(.12,cancel.set)
        timer.start()
        script="import time;time.sleep(12)"
        t=time.monotonic()
        try:
            with self.assertRaisesRegex(ValueError,"取消"):
                self.run_fake(script,cancel)
            with patch.object(reading,"TIMEOUT",.2),self.assertRaisesRegex(ValueError,"超时"):
                self.run_fake(script,threading.Event())
            self.assertLess(time.monotonic()-t,5)
        finally:
            timer.cancel()


if __name__=="__main__":
    unittest.main(verbosity=2)
