from pathlib import Path
p=Path(__file__).resolve().parents[1]
s=(p/"benchmark.py").read_text()
prefix=s[:s.index("try:\n assert os.geteuid()==0")]
suffix=s[s.index(' sample("idle_after_workload_70s")'):]
middle='''try:
 assert os.geteuid()==0
 R=json.loads((BASE/"results/benchmark-raw-part1.json").read_text())
 R["interruption"]="The controlling benchmark process was terminated by the tool runner during the final idle wait. The original daemon remained running. resume.py sampled that same daemon after more than 70 seconds idle, completed functional checks, and stopped it."
 last=datetime.datetime(2026,12,28,17,14,16,tzinfo=datetime.timezone.utc)
 R["resumed_idle_seconds_approx"]=(datetime.datetime.now(datetime.timezone.utc)-last).total_seconds()
'''
(p/"resume.py").write_text(prefix+middle+suffix)
