import re
src=open('/root/w/scripts/q19.py').read().split("exec(open('/root/w/scripts/q19_conn.py')")[0]
src=src.replace("P=json.load(open(S0+'parts.json'))","P={}").replace("/root/w/r16/mods/r19/","/root/w/r16/mods/r23/").replace("for f in glob.glob(D+'*'):os.remove(f)","")
exec(src)
_d=A.openDocument('/root/w/out9/GB16_Binocular_Telescope.FCStd');_O={o.Label:o for o in _d.Objects if hasattr(o,'Mass_kg')}
def _p(n):
    if n not in _O:return None
    o=_O[n];return dict(mat=o.Material,mass=o.Mass_kg,note=getattr(o,'Note',''),asm=o.Assembly,cont=o.getParentGeoFeatureGroup().Name,std=getattr(o,'StandardPart',None))
class _PP(dict):
    def __missing__(s,k):
        r=_p(k)
        if r is None:raise KeyError(k)
        return r
    def get(s,k,d=None):return _p(k) or d
P=_PP()
def raw(n):return _O[n].Shape.copy()
_c=open('/root/w/scripts/q19_conn.py').read().split('AN=')[0];exec(_c)
