import json
import pathlib
import tempfile
import unittest
from unittest.mock import patch
import subprocess
from autonomous_runner import run, STAGES

class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=pathlib.Path(self.tmp.name)
        self.plan=self.root/"plan.json"
        self.state=self.root/"state.json"
        self.plan.write_text(json.dumps({"commands":{s:[s] for s in STAGES}}))
    @patch("autonomous_runner.subprocess.run")
    def test_resume(self, execute):
        run(self.plan,self.state)
        self.assertEqual(execute.call_count,len(STAGES))
        run(self.plan,self.state)
        self.assertEqual(execute.call_count,len(STAGES))
    @patch("autonomous_runner.time.sleep")
    @patch("autonomous_runner.subprocess.run")
    def test_qc_blocks_publish(self,execute,sleep):
        def call(cmd,**kwargs):
            if cmd[0]=="qc":
                raise subprocess.CalledProcessError(1,cmd)
        execute.side_effect=call
        with self.assertRaises(subprocess.CalledProcessError):
            run(self.plan,self.state)
        self.assertEqual(sum(c.args[0]==["qc"] for c in execute.call_args_list),3)
        self.assertFalse(any(c.args[0]==["publish"] for c in execute.call_args_list))
    @patch("autonomous_runner.subprocess.run")
    def test_publish_uncertain(self,execute):
        def call(cmd,**kwargs):
            if cmd[0]=="publish":
                raise subprocess.CalledProcessError(1,cmd)
        execute.side_effect=call
        with self.assertRaises(subprocess.CalledProcessError):
            run(self.plan,self.state)
        with self.assertRaises(RuntimeError):
            run(self.plan,self.state)
        self.assertEqual(sum(c.args[0]==["publish"] for c in execute.call_args_list),1)
    @patch("autonomous_runner.subprocess.run")
    def test_missing_adapter(self,execute):
        self.plan.write_text(json.dumps({"commands":{}}))
        with self.assertRaises(ValueError):
            run(self.plan,self.state)
        execute.assert_not_called()

if __name__=="__main__":
    unittest.main()
