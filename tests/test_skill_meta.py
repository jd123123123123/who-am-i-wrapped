"""SKILL.md frontmatter and paths: every command the skill tells the agent to run is pre-approved by
allowed-tools, uses ${CLAUDE_SKILL_DIR}, and the claude.ai zip only carries keys an upload accepts."""
import importlib.util, pathlib, re, zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
SKILL = ROOT / 'skills' / 'who-am-i-wrapped'


def frontmatter(text):
    m = re.match(r'---\n(.*?\n)---\n', text, re.S)
    assert m, 'SKILL.md needs a frontmatter block'
    keys, cur = {}, None
    for line in m.group(1).splitlines():
        if line[:1].isspace() and cur: keys[cur] += '\n' + line.strip(); continue
        cur, _, val = line.partition(':'); cur = cur.strip(); keys[cur] = val.strip()
    return keys, text[m.end():]


def package():
    spec = importlib.util.spec_from_file_location('package_skill', ROOT / 'tools' / 'package_skill.py')
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


def test_frontmatter_fields():
    keys, body = frontmatter((SKILL / 'SKILL.md').read_text(encoding='utf-8'))
    assert keys['name'] == 'who-am-i-wrapped'
    assert keys['argument-hint'] and keys['allowed-tools']
    desc = keys['description'].lower()
    for trigger in ('who am i', 'wer bin ich', 'wrapped', 'poster'):
        assert trigger in desc, trigger
    assert len(keys['description']) <= 1536


def test_every_command_is_pre_approved():
    keys, body = frontmatter((SKILL / 'SKILL.md').read_text(encoding='utf-8'))
    rules = re.findall(r'Bash\((.*?) \*\)', keys['allowed-tools'])
    assert rules and all(r.startswith('python3 "${CLAUDE_SKILL_DIR}/scripts/') for r in rules)
    for script in {r.split('/scripts/')[1].rstrip('"') for r in rules}:
        assert (SKILL / 'scripts' / script).exists(), script
    commands = re.findall(r'python3 [^\s`]+', body)
    assert commands, 'SKILL.md names no command'
    for c in commands:
        assert c in rules, f'{c} is not covered by allowed-tools'
    assert not re.search(r'python3 scripts/', body), 'relative script path left in SKILL.md'


def test_upload_zip_has_only_accepted_keys(tmp_path):
    mod = package()
    keys, _ = frontmatter(mod.upload_skill_md((SKILL / 'SKILL.md').read_text(encoding='utf-8')))
    assert set(keys) <= set(mod.UPLOAD_KEYS) and 'argument-hint' not in keys
    out = mod.main()
    with zipfile.ZipFile(out) as z:
        zipped, body = frontmatter(z.read('who-am-i-wrapped/SKILL.md').decode('utf-8'))
        assert set(zipped) <= set(mod.UPLOAD_KEYS) and zipped['name'] == 'who-am-i-wrapped'
        assert '${CLAUDE_SKILL_DIR}' in body  # the fallback sentence in the body explains it where it is not filled in
        assert not any('__pycache__' in n for n in z.namelist())
