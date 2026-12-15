import json
import os
import tempfile
import unittest
from pathlib import Path

import nibabel as nib
import numpy as np
import scipy.io as sio
from dipy.io.stateful_tractogram import Space, StatefulTractogram

from pipeline.export import export_results


class ExportTest(unittest.TestCase):
    def test_tcks_output_contains_index_and_bundles(self):
        workdir = tempfile.TemporaryDirectory()
        self.addCleanup(workdir.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(workdir.name)

        reference = nib.Nifti1Image(np.zeros((4, 4, 4)), np.eye(4))
        line = np.array([[0, 0, 0], [1, 1, 1]], dtype=np.float32)
        classification = {
            "lh": {"ecc_0_3": StatefulTractogram([line], reference, Space.RASMM)},
            "rh": {"ecc_0_3": StatefulTractogram([], reference, Space.RASMM)},
        }
        out = Path("results")
        paths = {"ref": reference, "out_wmc": out / "wmc"}
        export_results(classification, paths, {"output_dir": out})

        root = out / "tcks"
        index = json.loads((root / "tcks.json").read_text())
        self.assertEqual(
            index,
            [
                {
                    "name": "OR_lh_ecc_0_3",
                    "filename": "OR_lh_ecc_0_3.tck",
                    "nfibers": 1,
                },
                {
                    "name": "OR_rh_ecc_0_3",
                    "filename": "OR_rh_ecc_0_3.tck",
                    "nfibers": 0,
                },
            ],
        )
        for entry in index:
            bundle = root / "tcks" / entry["filename"]
            self.assertEqual(
                len(nib.streamlines.load(str(bundle)).streamlines), entry["nfibers"]
            )
            self.assertTrue((out / "wmc" / "tracts" / entry["filename"]).is_file())
        self.assertFalse((out / "tcks.json").exists())
        self.assertFalse(list(root.glob("*.tck")))
        wmc = sio.loadmat(out / "wmc" / "classification.mat", simplify_cells=True)
        self.assertEqual(
            list(wmc["classification"]["names"]), [entry["name"] for entry in index]
        )
        self.assertEqual(wmc["classification"]["index"], 1)
