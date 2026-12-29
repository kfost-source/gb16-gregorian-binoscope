import zstandard,re,sys,os
f=sys.argv[1];b=bytearray(zstandard.ZstdDecompressor().stream_reader(open(f,'rb'),read_across_frames=True).read());n=len(b)
print(bytes(b[412051270:412051480]) if n>412051480 else '')
for m in list(re.finditer(rb'(//|C:)?[ -~]{0,40}(Users[\\/]|Program Files)[ -~]*',b)):
    s=b.index(b'C:',max(0,m.start()-60)) if b'C:' in b[max(0,m.start()-60):m.end()] else m.start();print(s,bytes(b[s:m.end()]));b[s:m.end()]=bytes(m.end()-s)
assert len(b)==n;c=zstandard.ZstdCompressor(level=3,threads=2)
with open(f+'.new','wb') as h:
    for i in range(0,n,1<<20):h.write(c.compress(bytes(b[i:i+(1<<20)])))
