#!/usr/bin/env python3
"""Offline tests: converter selection for older AODs and the run-time converter wrap."""
import os
import stat
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
os.environ.setdefault("O2DPG_ROOT", REPO)
sys.path.insert(0, os.path.dirname(HERE))

import o2dpg_analysis_converters as conv
import o2dpg_analysis_test_workflow as wf

# tables of a 2-tag AOD from async-2024-pp-apass1-v7 and of a current one (abridged)
OLD_AOD = ["O2bc_001", "O2collision_001", "O2mccollision", "O2trackextra_001", "O2trackqa", "O2v0_002", "O2zdc_001"]
NEW_AOD = ["O2bc_001", "O2collision_001", "O2mccollision_001", "O2trackextra_002", "O2trackqa_003", "O2v0_002", "O2zdc_001"]


class TestSelectConverters(unittest.TestCase):

  def test_old_aod(self):
    self.assertEqual(conv.select_converters(OLD_AOD),
                     ["o2-analysis-tracks-extra-v002-converter", "o2-analysis-mccollision-converter"])

  def test_current_aod(self):
    self.assertEqual(conv.select_converters(NEW_AOD), [])

  def test_no_converter_without_its_input(self):
    # O2v0_002 is current, so the v0 converter (input O2v0_001) must not be added
    self.assertNotIn("o2-analysis-v0converter", conv.select_converters(["O2v0_002"]))


class TestWorkflow(unittest.TestCase):

  def make(self, **kwargs):
    workflow = []
    out = tempfile.mkdtemp()
    wf.add_analysis_tasks(workflow, "/data/AO2D.root", out, is_mc=True, collision_system="pp", **kwargs)
    return workflow

  def test_runtime_converters(self):
    cmd = self.make(autoset_converters=True)[0]["cmd"]
    self.assertTrue(cmd.startswith('eval "$(${O2DPG_ROOT}/MC/analysis_testing/o2dpg_analysis_converters.py --aod-file /data/AO2D.root'))
    self.assertTrue(cmd.rstrip().endswith('-b"'))
    self.assertNotIn("'", cmd)

  def test_no_converters_by_default(self):
    cmd = self.make()[0]["cmd"]
    self.assertNotIn("eval", cmd)
    self.assertNotIn("converter", cmd)


class TestRuntimeWrapInShell(unittest.TestCase):

  def test_eval_runs_converters_then_pipe(self):
    # a stand-in converter script that prints one pipe stage
    root = tempfile.mkdtemp()
    script = os.path.join(root, "MC", "analysis_testing", "o2dpg_analysis_converters.py")
    os.makedirs(os.path.dirname(script))
    with open(script, "w") as f:
      f.write("#!/bin/sh\nprintf 'echo converted | '\n")
    os.chmod(script, os.stat(script).st_mode | stat.S_IEXEC)
    cmd = wf.converters_at_runtime('tr a-z A-Z && echo "$HOME" > /dev/null', "/data/AO2D.root", "/cfg.json")
    out = subprocess.run(["bash", "-c", cmd], env=dict(os.environ, O2DPG_ROOT=root), capture_output=True, text=True)
    self.assertEqual(out.returncode, 0, out.stderr)
    self.assertEqual(out.stdout.strip(), "CONVERTED")


if __name__ == "__main__":
  unittest.main()
