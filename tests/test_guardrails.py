from buildmedic.guardrails import disposition, pr_body

def test_fix_only_when_root_cause_changed():
    assert disposition('dependency',['sandbox/dependency_app.py'])=='fix_pr'
    assert disposition('dependency',['fixes/note.md'])=='issue_only'
    assert disposition('test',['sandbox/test_app.py'])=='fix_pr'
    assert disposition('lint',['sandbox/test_app.py'])=='issue_only'

def test_buildmedic_prefix():
    assert pr_body(1,'x').startswith('Opened by BuildMedic (automated)')
