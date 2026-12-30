#!/usr/bin/env python3
"""Build the next Vortex from the latest published binaries plus the UI files here.
usage: python3 source/build.py NEWVERSION [--ks vortex.keystore --pw PASSWORD]
Needs apktool, zipalign, apksigner, aapt. Without --ks only Windows is built."""
import argparse,base64,gzip,glob,hashlib,json,os,re,struct,subprocess,tempfile
p=argparse.ArgumentParser();p.add_argument('new');p.add_argument('--ks');p.add_argument('--pw');p.add_argument('--android-only',action='store_true');A=p.parse_args()
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'));new=A.new
run=lambda *c:subprocess.run(c,check=True,capture_output=True,text=True).stdout
def latest(os_):
    j=json.load(open(os_+'/versions.json'));assert all(v['version']!=new for v in j['versions']),'version exists';return j
def publish(os_,j,path):
    b=open(path,'rb').read();j['versions'].insert(0,{'version':new,'file':path,'sha256':hashlib.sha256(b).hexdigest(),'size':len(b)})
    open(os_+'/versions.json','w').write(json.dumps(j,indent=1));print('built',path)
def ui(name,old):
    h=open('source/'+name).read();h,n=re.subn(r'Vortex \d+(\.\d+)+(?=</div>)','Vortex '+new,h);assert n==1
    open('source/'+name,'w').write(h);return h.encode()

def pack(page):
    try:from zopfli.gzip import compress as squeeze  # pip install zopfli: a few % smaller
    except ImportError:squeeze=lambda b:gzip.compress(b,9,mtime=0)
    z=base64.b64encode(squeeze(page)).decode()
    return ('<!doctype html><html lang="en" translate="no"><meta name="google" content="notranslate"><meta charset="utf-8"><title>Vortex</title><link rel="icon" href="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAEAAAABABAMAAABYR2ztAAAAMFBMVEVdXV0mJibj4+MAAACHh4cAAAAAAAAAAAAAAAC4uLioqKjIyMjW1tb9/f2Xl5cXFxfdqjDLAAAAEHRSTlP/9P+a/2Yu/gD/////////I7BEJAAABUdJREFUeNptlX9MVWUYxz/nvRe491ZyrlZO2PB0XU0I15XNQmOLNbBVllBmZCqn/EWaeVcLBJzdVoqwOS/pIJY14g9Ra0XT6bBWF505awXL1Gozj1eFFVv3hMjlngvn9Mfh8kN7/3r2PN897/t8n/d5vtIuJs6ln6+pGCfn5E3yOYrGTfNwrs8PDp93X6Y87hXj1mjj4qS51t1zOyAxoE7kTZ3dcStgdJAp57GeqQDzAwBXy+6Lm882BAFmaXZEsqvoVoDqFUsBuGNVJWDOmFRFwgO0ZN/ndbvdbrco7swEqXPuxBVHgY/rJRksHSS57Afg0Yk3JAohvsOLFaV4GVEdb1kInB3jgKNgVHuxUiqeqa8/X1Wi421uHUvhKIJEBjTd57JigU2LVn57We3aUehK9Q8iOufaVXQrxHNkK3bRaGlUMPs2BPaG5N4+uxABpgItMv0vxhd9lfXnn5HMIx++vcWqAoQGjiKMBPHVLuu1fx+897IOVnRg7aYKZy7AoXwEXIDDMsOB/aYmfD6fTzEjx9vrAFgFAhTohkreVETW/cXFz0cU81KNmiTBUZQwiP/j6ptD7IEZyygoWLBhZiz6wBv5AHTOFTjhkGxVQuqzL1UA1O0cQDtst6oQR1GPjDS/Pwd4xA9AnZq+IHp3eRjA9AjCGKVkArAZgPTjdc8R0QEYwfF4NiP3pL2cD7R98b0fWHHX+ekLovo1AMdfYhQaZCkAGC07e4B4yJPZ/hzuIAA9woR0egF2ZWQsBGiCg1uUiP2xNdELhXgBnmRoj9H8WnuBypYYtAKwWui4XrEOAMbfvHoyt3v0VPUF9h3IM90AWEJjQCcM3MXQe/sLYYhtKiElOU1OsEAGPungqR7gDFLIk/GGIo19ew2QNKCXsgaAIMOLKU/BCgKYQsUJQaCQ0Ta4OkeFDKYNEFEAUp2A7DT2SEOf0bQc63gVNem1fNQOerKhHl23fvxaNtA0BqGt4A9z0gwKuFH1Fv9cHvcM2nM7XWH3TyEQkLp+vQTIKMq5J6ADQ4A0R+f6Om3yfmjCc+2M2rJPYfRd1qXW/xqQUEG0AkyLoIUp3wmXfoHeVAZg2BUmjCEUgGGZDoPPgrh0QD3Bp8CADoixK1Rz1nY1pnMTuLEhMNRLkmE7AzLTYngWsh3MJ95vRQWcSBpC2G0vVy4dOEbb1nfmncnty+H1ALBT/juIJDIAGILQLDwFTZvPBZytNAKkMwJtY49Ij5juSmjuALaVUwZwBS8owgHAcID+pqUqJcCN5usqEO+wDoBf2ETwlmIeWntsowyk7loM0CDTg6E4ilwyQIplxWpGVs4EmBkGKC3t9yF5BPY4DQcV80j7TwAY2UC8kVFwIBixqXpBcKU9BFBdk9kKh2WrEsJIu4jaiLZWTWTVhXE2Z0WWhIyFOM+CFydoNplleWiR2lowNX7n0EKuggmOIqYnAOLNsbTZ0Wg0GtXF7Kfnr8PamE9bPgJSAGipr3sh4lNA+LKWb22BvgCUjK9B4jnpsYvxP0oVzP41gb0h2VodSK5BcoEGJHd2+7zlxcXrz21tDsn0BeBUUg6+LMTY2oWVWDUUxNW4qERmsFpl5J4kIDEI8Wwvlu5d5PkmKslEKyugqyS5zFPCkFYbRfJy+nO8MtGDFTBSMqEXS4A1tbZWgKUffBg4PUlxHL/JkBe8OXs4nqYPO15dDpi2vDptnh9qVGGDq2rwqaaVXUPnACM2Y7KoMTowVRa54p+qm447p8a7/Lcqb8q01omwcaXkdu12bDmRNPfH/P+n/lJu7+mTfozvpGUT4s9/OJD7PeMvxncAAAAASUVORK5CYII="><body style="background:#000;color:#fff;font:16px sans-serif"><script>(async()=>{try{'
      f'const b=Uint8Array.from(atob("{z}"),c=>c.charCodeAt(0)),t=await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream("gzip"))).text();'
      'document.open();document.write(t);document.close()}catch(e){document.body.textContent="Vortex could not open its screen. Update Microsoft Edge, then try again."}})()</scr'+'ipt>').encode()

def windows():
    j=latest('desktop');old=j['versions'][0]['version'];d=bytearray(open(j['versions'][0]['file'],'rb').read())
    pe=struct.unpack_from('<I',d,0x3c)[0];n,osz=struct.unpack_from('<H',d,pe+6)[0],struct.unpack_from('<H',d,pe+20)[0]
    base=struct.unpack_from('<Q',d,pe+48)[0];o=pe+24+osz+40*(n-1);assert d[o:o+5]==b'.vxui'
    vs,va,rs,ro=struct.unpack_from('<IIII',d,o+8);start=base+va
    i=d.find(struct.pack('<Q',start));assert i>=0;n_old=struct.unpack_from('<Q',d,i+8)[0]
    k=d.find(struct.pack('<Q',start+n_old));assert k>=0 and d[ro+n_old:ro+vs].decode()==old
    ui('desktop.html',old);html=pack(run('node','source/minify.js','source/desktop.html').encode())
    assert len(html)<=n_old,f'screen code is {len(html)-n_old} bytes too big';html=html.ljust(n_old)
    # never change sizes or headers: only bytes inside the space 6.9.2 already uses
    assert len(new)==len(old),'version must be the same length';d[ro:ro+n_old+len(new)]=html+new.encode()
    import zipfile;apk=zipfile.ZipFile(json.load(open('android/versions.json'))['versions'][0]['file'])
    for k in ('work','chill','sleep'):
        a=apk.read(f'assets/{k}.jpg');b=open(f'source/art/{k}.webp','rb').read();i=d.find(a)
        if i>=0:assert len(b)<=len(a);d[i:i+len(a)]=b.ljust(len(a),b'\0')
    path=f'desktop/{new}/Vortex.exe';os.makedirs(os.path.dirname(path));open(path,'wb').write(d);publish('desktop',j,path)

def manifest(data,old,code_old,code):
    d=bytearray(data);size,n,_,flags,sstart=struct.unpack_from('<IIIII',d,12);assert not flags&256
    S=[]
    for off in struct.unpack_from('<%dI'%n,d,36):
        q=8+sstart+off;l=struct.unpack_from('<H',d,q)[0];S.append(d[q+2:q+2+2*l].decode('utf-16le'))
    S[S.index(old)]=new
    inet=S.index('android.permission.INTERNET');add=[]
    for p_ in ('android.permission.RECORD_AUDIO','android.permission.MODIFY_AUDIO_SETTINGS',
               'android.permission.ACCESS_FINE_LOCATION','android.permission.ACCESS_COARSE_LOCATION'):
        if p_ not in S:add.append((len(S),p_));S.append(p_)
    n=len(S);blob=bytearray();offs=[]
    for s in S:offs.append(len(blob));blob+=struct.pack('<H',len(s))+s.encode('utf-16le')+b'\0\0'
    blob+=bytes(-len(blob)%4)
    pool=struct.pack('<HHIIIIII',1,28,28+4*n+len(blob),n,0,flags,28+4*n,0)+struct.pack('<%dI'%n,*offs)+blob
    rest=bytearray(d[8+size:]);q=0
    while q<len(rest):
        typ,_,sz=struct.unpack_from('<HHI',rest,q)
        if typ==0x102 and struct.pack('<I',inet) in rest[q+36:q+sz]:
            end=q+sz+struct.unpack_from('<I',rest,q+sz+4)[0];el=bytes(rest[q:end]);extra=b''
            for i,_n in add:extra+=el[:36]+el[36:sz].replace(struct.pack('<I',inet),struct.pack('<I',i))+el[sz:]
            rest[end:end]=extra;break
        q+=sz
    else:raise SystemExit('INTERNET permission not found')
    out=d[:8]+pool+rest;struct.pack_into('<I',out,4,len(out))
    a=struct.pack('<HBBI',8,0,0x10,code_old);assert out.count(a)==1
    return bytes(out).replace(a,struct.pack('<HBBI',8,0,0x10,code))

MIC='''
.method public onPermissionRequest(Landroid/webkit/PermissionRequest;)V
    .locals 4
    iget-object v0, p0, Llk/vortex/app/MainActivity$3;->this$0:Llk/vortex/app/MainActivity;
    const-string v1, "android.permission.RECORD_AUDIO"
    invoke-virtual {v0, v1}, Landroid/app/Activity;->checkSelfPermission(Ljava/lang/String;)I
    move-result v2
    if-eqz v2, :ok
    const/4 v3, 0x1
    new-array v2, v3, [Ljava/lang/String;
    const/4 v3, 0x0
    aput-object v1, v2, v3
    const/16 v3, 0x51
    invoke-virtual {v0, v2, v3}, Landroid/app/Activity;->requestPermissions([Ljava/lang/String;I)V
    invoke-virtual {p1}, Landroid/webkit/PermissionRequest;->deny()V
    return-void
    :ok
    const/4 v3, 0x1
    new-array v2, v3, [Ljava/lang/String;
    const/4 v3, 0x0
    const-string v1, "android.webkit.resource.AUDIO_CAPTURE"
    aput-object v1, v2, v3
    invoke-virtual {p1, v2}, Landroid/webkit/PermissionRequest;->grant([Ljava/lang/String;)V
    return-void
.end method
'''
GEO='''
.method public onGeolocationPermissionsShowPrompt(Ljava/lang/String;Landroid/webkit/GeolocationPermissions$Callback;)V
    .locals 5
    iget-object v0, p0, Llk/vortex/app/MainActivity$3;->this$0:Llk/vortex/app/MainActivity;
    const-string v1, "android.permission.ACCESS_FINE_LOCATION"
    const-string v2, "android.permission.ACCESS_COARSE_LOCATION"
    invoke-virtual {v0, v1}, Landroid/app/Activity;->checkSelfPermission(Ljava/lang/String;)I
    move-result v3
    if-eqz v3, :ok
    invoke-virtual {v0, v2}, Landroid/app/Activity;->checkSelfPermission(Ljava/lang/String;)I
    move-result v3
    if-eqz v3, :ok
    iput-object p1, v0, Llk/vortex/app/MainActivity;->geoOrigin:Ljava/lang/String;
    iput-object p2, v0, Llk/vortex/app/MainActivity;->geoCall:Landroid/webkit/GeolocationPermissions$Callback;
    filled-new-array {v1, v2}, [Ljava/lang/String;
    move-result-object v3
    const/16 v4, 0x52
    invoke-virtual {v0, v3, v4}, Landroid/app/Activity;->requestPermissions([Ljava/lang/String;I)V
    return-void
    :ok
    const/4 v3, 0x1
    const/4 v4, 0x0
    invoke-interface {p2, p1, v3, v4}, Landroid/webkit/GeolocationPermissions$Callback;->invoke(Ljava/lang/String;ZZ)V
    return-void
.end method
'''
ANSWER='''
.method public onRequestPermissionsResult(I[Ljava/lang/String;[I)V
    .locals 5
    const/16 v0, 0x52
    if-ne p1, v0, :done
    iget-object v1, p0, Llk/vortex/app/MainActivity;->geoCall:Landroid/webkit/GeolocationPermissions$Callback;
    if-eqz v1, :done
    const/4 v2, 0x1
    const-string v0, "android.permission.ACCESS_FINE_LOCATION"
    invoke-virtual {p0, v0}, Landroid/app/Activity;->checkSelfPermission(Ljava/lang/String;)I
    move-result v0
    if-eqz v0, :tell
    const-string v0, "android.permission.ACCESS_COARSE_LOCATION"
    invoke-virtual {p0, v0}, Landroid/app/Activity;->checkSelfPermission(Ljava/lang/String;)I
    move-result v0
    if-eqz v0, :tell
    const/4 v2, 0x0
    :tell
    iget-object v3, p0, Llk/vortex/app/MainActivity;->geoOrigin:Ljava/lang/String;
    const/4 v4, 0x0
    invoke-interface {v1, v3, v2, v4}, Landroid/webkit/GeolocationPermissions$Callback;->invoke(Ljava/lang/String;ZZ)V
    const/4 v1, 0x0
    iput-object v1, p0, Llk/vortex/app/MainActivity;->geoCall:Landroid/webkit/GeolocationPermissions$Callback;
    :done
    return-void
.end method
'''
# our own page stays in the app; WhatsApp and SMS links open in their apps; everything else is blocked
LINKS='''.method public shouldOverrideUrlLoading(Landroid/webkit/WebView;Ljava/lang/String;)Z
    .locals 4
    iget-object v0, p0, Llk/vortex/app/MainActivity$2;->val$url:Ljava/lang/String;
    invoke-virtual {p2, v0}, Ljava/lang/String;->startsWith(Ljava/lang/String;)Z
    move-result v0
    if-eqz v0, :outside
    const/4 v0, 0x0
    return v0
    :outside
    const-string v0, "whatsapp:"
    invoke-virtual {p2, v0}, Ljava/lang/String;->startsWith(Ljava/lang/String;)Z
    move-result v0
    if-nez v0, :open
    const-string v0, "sms:"
    invoke-virtual {p2, v0}, Ljava/lang/String;->startsWith(Ljava/lang/String;)Z
    move-result v0
    if-nez v0, :open
    const-string v0, "https://wa.me/"
    invoke-virtual {p2, v0}, Ljava/lang/String;->startsWith(Ljava/lang/String;)Z
    move-result v0
    if-eqz v0, :done
    :open
    iget-object v0, p0, Llk/vortex/app/MainActivity$2;->this$0:Llk/vortex/app/MainActivity;
    :try_start
    new-instance v1, Landroid/content/Intent;
    const-string v2, "android.intent.action.VIEW"
    invoke-static {p2}, Landroid/net/Uri;->parse(Ljava/lang/String;)Landroid/net/Uri;
    move-result-object v3
    invoke-direct {v1, v2, v3}, Landroid/content/Intent;-><init>(Ljava/lang/String;Landroid/net/Uri;)V
    invoke-virtual {v0, v1}, Landroid/app/Activity;->startActivity(Landroid/content/Intent;)V
    :try_end
    .catch Landroid/content/ActivityNotFoundException; {:try_start .. :try_end} :missing
    goto :done
    :missing
    const-string v1, "No app on this phone can send that"
    const/4 v2, 0x1
    invoke-static {v0, v1, v2}, Landroid/widget/Toast;->makeText(Landroid/content/Context;Ljava/lang/CharSequence;I)Landroid/widget/Toast;
    move-result-object v1
    invoke-virtual {v1}, Landroid/widget/Toast;->show()V
    :done
    const/4 v0, 0x1
    return v0
.end method'''
def phone(folder):
    def edit(name,fn):
        p=folder+name;c=open(p).read();open(p,'w').write(fn(c))
    if 'onGeolocationPermissionsShowPrompt' not in open(folder+'MainActivity$3.smali').read():
        edit('MainActivity$3.smali',lambda c:c+GEO)
        def activity(c):
            mark='# instance fields\n';assert mark in c
            return c.replace(mark,mark+'.field geoCall:Landroid/webkit/GeolocationPermissions$Callback;\n\n.field geoOrigin:Ljava/lang/String;\n\n',1)+ANSWER
        edit('MainActivity.smali',activity)
    if '"whatsapp:"' not in open(folder+'MainActivity$2.smali').read():
        def links(c):
            c,n=re.subn(r'\.method public shouldOverrideUrlLoading\(.*?\.end method',lambda m:LINKS,c,flags=re.S);assert n==1
            return c
        edit('MainActivity$2.smali',links)
def android():
    j=latest('android');old=j['versions'][0]['version'];src=j['versions'][0]['file']
    code_old=int(re.search(r"versionCode='(\d+)'",run('aapt','dump','badging',src)).group(1))
    t=tempfile.mkdtemp();dec=t+'/dec';run('apktool','d','-r','-f','-o',dec,src)
    open(dec+'/assets/index.html','wb').write(ui('android.html',old))
    for f in glob.glob(dec+'/smali/lk/vortex/app/*.smali'):
        s=open(f).read();open(f,'w').write(s.replace(f'"{old}"',f'"{new}"'))
    for k in ('work','chill','sleep'):
        open(f'{dec}/assets/{k}.jpg','wb').write(open(f'source/art/{k}.webp','rb').read())
    w=dec+'/smali/lk/vortex/app/MainActivity$3.smali';c=open(w).read()
    if 'onPermissionRequest' not in c:open(w,'w').write(c+MIC)
    phone(dec+'/smali/lk/vortex/app/')
    m=dec+'/AndroidManifest.xml';data=manifest(open(m,'rb').read(),old,code_old,code_old+1);open(m,'wb').write(data)
    run('apktool','b','-o',t+'/u.apk',dec);run('zipalign','-f','4',t+'/u.apk',t+'/a.apk')
    path=f'android/{new}/Vortex.apk';os.makedirs(os.path.dirname(path))
    run('apksigner','sign','--ks',A.ks,'--ks-pass','pass:'+A.pw,'--v4-signing-enabled','false','--out',path,t+'/a.apk')
    publish('android',j,path)

if not A.android_only:windows()
if A.ks:android()
