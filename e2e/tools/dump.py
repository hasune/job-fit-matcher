"""디버그: 한 조합을 실행해 메일 텍스트·HTML·웹훅·로그를 artifacts/dump-<country>-<lang>/ 에 저장."""
import json, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
from conftest import ART, claude_calls, mails, make_home, records, reset, run_jobfit  # noqa: E402

country, lang = sys.argv[1], sys.argv[2]
reset()
home = make_home(Path(tempfile.mkdtemp()), country, lang)
p = run_jobfit(home, "run", *sys.argv[3:])
out = ART / f"dump-{country}-{lang}"
out.mkdir(parents=True, exist_ok=True)
(out / "stdout.txt").write_text(p.stdout + "\n--- stderr ---\n" + p.stderr)
ms = mails()
for i, m in enumerate(ms):
    (out / f"mail{i}.txt").write_text(m["Subject"] + "\n\n" + m["Text"])
    (out / f"mail{i}.html").write_text(m["HTML"])
(out / "hooks.json").write_text(json.dumps(records(), ensure_ascii=False, indent=1))
(out / "claude.json").write_text(json.dumps(claude_calls(home), ensure_ascii=False, indent=1))
print(out, len(ms), p.returncode)
