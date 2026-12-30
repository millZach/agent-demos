import sys
env={}
sys.argv.extend(['motion','finecheck'])
exec(compile(open('build.py').read(),'build.py','exec'),env)
assert len(env['hobs'])==2
env['run']('deliver')
env.clear()
exec(compile(open('roundtrip.py').read(),'roundtrip.py','exec'),{})
