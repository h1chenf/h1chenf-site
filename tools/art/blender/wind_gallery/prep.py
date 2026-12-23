import sys; import scene, tone; tone.run([x for x in sys.argv[1:] if x != '全'] or None, '全' in sys.argv)
