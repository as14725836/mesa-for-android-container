# SPDX-License-Identifier: MIT
"""Exercise the workflow's artifact checks with real ar archives."""

from pathlib import Path
import subprocess
import tempfile
import textwrap
import unittest


WORKFLOW = Path(__file__).resolve().parents[1] / "workflows/kgsl-build-verify.yml"
MEMBERS = [f"kgsl_kgsl_{source}.c.o" for source in ("device", "bo", "pipe", "ringbuffer_sp")]
ARTIFACTS = [
    "src/gallium/drivers/zink/libzink.a",
    "src/gallium/targets/dri/libgallium-test.so",
    "src/egl/libEGL.so",
    "src/freedreno/vulkan/libvulkan_freedreno.so",
]


def artifact_check_code():
    step = WORKFLOW.read_text(encoding="utf-8").split(
        "      - name: 确认 KGSL 后端产物\n        run: |\n", 1
    )[1].split("\n      - name:", 1)[0]
    return textwrap.dedent(step)


class KgslBuildTests(unittest.TestCase):
    def run_check(self, *, missing_member=None, missing_artifact=None,
                  empty_artifact=None, missing_archive=False, bad_archive=False):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / "builddir/src/freedreno/drm/libfreedreno_drm.a"
            archive.parent.mkdir(parents=True)
            members = []
            for name in MEMBERS:
                if name != missing_member:
                    member = root / name
                    member.write_bytes(b"object")
                    members.append(str(member))
            subprocess.run(["ar", "rcs", str(archive), *members], check=True,
                           capture_output=True)
            if missing_archive:
                archive.unlink()
            elif bad_archive:
                archive.write_bytes(b"not an archive")
            for name in ARTIFACTS:
                if name != missing_artifact:
                    artifact = root / "builddir" / name
                    artifact.parent.mkdir(parents=True, exist_ok=True)
                    artifact.write_bytes(b"" if name == empty_artifact else b"library")
            return subprocess.run(
                ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c",
                 artifact_check_code()], cwd=root, capture_output=True, text=True
            )

    def test_complete_build_passes(self):
        result = self.run_check()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_each_kgsl_backend_object_is_required(self):
        for member in MEMBERS:
            with self.subTest(member=member):
                self.assertNotEqual(self.run_check(missing_member=member).returncode, 0)

    def test_each_driver_artifact_is_required(self):
        for artifact in ARTIFACTS:
            with self.subTest(artifact=artifact):
                self.assertNotEqual(self.run_check(missing_artifact=artifact).returncode, 0)

    def test_empty_driver_artifacts_are_rejected(self):
        for artifact in ARTIFACTS:
            with self.subTest(artifact=artifact):
                self.assertNotEqual(self.run_check(empty_artifact=artifact).returncode, 0)

    def test_missing_archive_is_rejected(self):
        self.assertNotEqual(self.run_check(missing_archive=True).returncode, 0)

    def test_corrupt_archive_is_rejected(self):
        self.assertNotEqual(self.run_check(bad_archive=True).returncode, 0)


if __name__ == "__main__":
    unittest.main()
