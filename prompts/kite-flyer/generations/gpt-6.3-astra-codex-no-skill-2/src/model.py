exec(open('geo.py').read())
for filename in sys.argv[1:] or ['head','hair','coat','legs','gear','arms','hands']:
 if os.path.exists(filename+'.py'):exec(compile(open(filename+'.py').read(),filename+'.py','exec'))
save()
