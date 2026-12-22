"""Small generated RGGB DNG for testing decoder integration without a camera."""
import struct
def dng(path):
    def pack(fmt,*args):return struct.pack('<'+fmt,*args)
    tags={}
    def add(tag,kind,*values):
        if kind==2:data=values[0].encode()+b'\0';n=len(data)
        else:
            data=pack({1:'B',3:'H',4:'I',5:'I',10:'i'}[kind]*len(values),*values)
            n=len(values)//(2 if kind in (5,10) else 1)
        tags[tag]=(kind,n,data)
    for tag,value in {256:128,257:96,258:16,259:1,262:32803,277:1,278:96,284:1,50714:128,50717:4095,50778:21}.items():add(tag,3,value)
    add(271,2,'Synthetic');add(272,2,'Synthetic Fixture');add(273,4,0);add(279,4,128*96*2)
    add(33421,3,2,2);add(33422,1,0,1,1,2);add(50706,1,1,4,0,0);add(50707,1,1,1,0,0)
    add(50708,2,'Synthetic Fixture');add(50721,10,1,1,0,1,0,1,0,1,1,1,0,1,0,1,0,1,1,1)
    add(50728,5,1,2,1,1,2,3);add(50829,4,2,4,94,124)
    def header():
        out=b'II*\0'+pack('IH',8,len(tags));offset=14+len(tags)*12;extra=b''
        for tag,(kind,n,data) in sorted(tags.items()):
            out+=pack('HHI',tag,kind,n)
            if len(data)<=4:out+=data.ljust(4,b'\0')
            else:out+=pack('I',offset+len(extra));extra+=data+b'\0'*(len(data)%2)
        return out+bytes(4)+extra
    add(273,4,len(header()))
    path.write_bytes(header()+pack('H'*128*96,*[i%4096 for i in range(128*96)]))
