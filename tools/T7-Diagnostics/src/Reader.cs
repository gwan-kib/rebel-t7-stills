using System;
using System.IO;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text.RegularExpressions;
using System.Diagnostics;
using System.Web.Script.Serialization;
using Devices;
using K=Devices._tagpropertykey;
using V=Devices.IPortableDeviceValues;
using Map=System.Collections.Generic.Dictionary<string,object>;

// The generated manager maps an array to a single string. Supply the actual
// pointer array and free each CoTaskMem allocation returned by Windows.
[ComImport,Guid("a1567595-4c2f-4574-a6fa-ecef917b9a40"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface Manager { void GetDevices(IntPtr array,ref uint count); }
[ComImport,Guid("89b2e422-4f1b-4316-bcef-a44afea83eb3"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface Variants { void GetCount(out uint count); void GetAt(uint index,IntPtr value); }

class Reader {
 [DllImport("ole32.dll")] static extern int PropVariantClear(IntPtr p);
 static string[] Strings(IPortableDevicePropVariantCollection values) {
    var v=(Variants)values; uint count; v.GetCount(out count);
    List<string> result=new List<string>();
    IntPtr p=Marshal.AllocCoTaskMem(24);
    try {for(uint i=0;i<Math.Min(4096,count);i++) {
      Marshal.WriteInt64(p,0); v.GetAt(i,p);
      try {int t=Marshal.ReadInt16(p);IntPtr a=Marshal.ReadIntPtr(p,8);
        if(t==31 && a!=IntPtr.Zero) result.Add(Marshal.PtrToStringUni(a));
        if(t==72 && a!=IntPtr.Zero) result.Add(Marshal.PtrToStructure(a,typeof(Guid)).ToString());
        if(t==19 || t==3) result.Add(Marshal.ReadInt32(p,8).ToString());
      } finally {PropVariantClear(p);}
    }} finally{Marshal.FreeCoTaskMem(p);}
    return result.ToArray();
 }
 static string[] Ids() {
   Manager m=(Manager)(object)new PortableDeviceManagerClass();
   uint n=0; m.GetDevices(IntPtr.Zero,ref n); if(n==0)return new string[0];
   if(n>1024)throw new InvalidDataException();
   IntPtr buf=Marshal.AllocCoTaskMem((int)n*IntPtr.Size);
   var ids=new List<string>(); uint cap=n;
   for(int i=0;i<cap;i++)Marshal.WriteIntPtr(buf,i*IntPtr.Size,IntPtr.Zero);
   try { m.GetDevices(buf,ref n);
     for(int i=0;i<Math.Min(n,cap);i++){
       IntPtr a=Marshal.ReadIntPtr(buf,i*IntPtr.Size);
       if(a!=IntPtr.Zero)ids.Add(Marshal.PtrToStringUni(a));
     }
   } finally {for(int i=0;i<cap;i++) Marshal.FreeCoTaskMem(Marshal.ReadIntPtr(buf,i*IntPtr.Size));Marshal.FreeCoTaskMem(buf);}
   return ids.ToArray();
 }
 const string client="204d9f0c-2292-4080-9f42-40664e70f859",dev="26d4979a-e643-4626-9e2b-736dc0c92fdc",
 storage="01a3057a-74d6-4e80-bea7-dc4c212ce50a",obj="ef6b490d-5cd8-437a-affc-da8b60ee4a3c",
 attr="ab7943d8-6332-445f-a00d-8d5ef1e96f37";
 static K Key(string s,uint id){return new K{fmtid=new Guid(s),pid=id};}
 static string Code(K k){return k.fmtid.ToString()+"/"+k.pid;}
 static IPortableDeviceProperties props;
 static IPortableDeviceContent content;
 static IPortableDeviceCapabilities caps;
 static Map report=new Map();
 static List<string> warnings=new List<string>();
 static void Try(string label,Action run){try{run();}catch(Exception e){warnings.Add(label+" 0x"+e.HResult.ToString("X8"));}}
 static string[] Keys(IPortableDeviceKeyCollection c) {
   uint n=0;c.GetCount(ref n); List<string> codes=new List<string>();
   for(uint i=0;i<Math.Min(n,4096);i++){K k=new K();c.GetAt(i,ref k);codes.Add(Code(k));}
   return codes.ToArray();
 }
 static V Read(string id,string category,params uint[] fields){
   var keys=(IPortableDeviceKeyCollection)(object)new Types.PortableDeviceKeyCollectionClass();
   foreach(uint field in fields){K k=Key(category,field);keys.Add(ref k);}
   V v;props.GetValues(id,keys,out v);return v;
 }
 static string Text(V v,string c,uint id){K k=Key(c,id);string s;v.GetStringValue(ref k,out s);return s;}
 static uint Num(V v,string c,uint id){K k=Key(c,id);uint n;v.GetUnsignedIntegerValue(ref k,out n);return n;}
 static ulong Large(V v,string c,uint id){K k=Key(c,id);ulong n;v.GetUnsignedLargeIntegerValue(ref k,out n);return n;}
 static Map Describe(string id,K key){
   Map r=new Map();r["id"]=Code(key);
   V v;props.GetPropertyAttributes(id,ref key,out v);
   foreach(uint n in new uint[]{3,4}){
     try{K k=Key(attr,n);int b;v.GetBoolValue(ref k,out b);r[n==3?"read":"write"]=b!=0;}catch(COMException){}
   }
   foreach(uint n in new uint[]{8,9,10}) {
     try{r[n==8?"min":n==9?"max":"step"]=Num(v,attr,n);}catch(COMException){}
   }
   try {var k=Key(attr,11);IPortableDevicePropVariantCollection vs;v.GetIPortableDevicePropVariantCollectionValue(ref k,out vs);
     var nums=new List<object>();foreach(var s in Strings(vs)){
       int x; Guid g;
       if(Int32.TryParse(s,out x))nums.Add(x);
       else if(key.pid==2 && Regex.IsMatch(s,@"^\d{1,5}\s*[xX]\s*\d{1,5}$"))nums.Add(s);
       else if(key.pid==3 && Guid.TryParse(s,out g))nums.Add(g.ToString());
     }r["choices"]=nums;
   } catch(COMException){}
   return r;
 }
 static string[] Stores() {
   Guid g=new Guid("23f05bbc-15de-4c2a-a55b-a9af5ce412ef");
   IPortableDevicePropVariantCollection v; caps.GetFunctionalObjects(ref g,out v);return Strings(v);
 }
 const string still="58c571ec-1bcb-42a7-8ac5-bb291573a260";
 static void Still(){
    var g=new Guid("613ca327-ab93-4900-b4fa-895bb5874b79");
    IPortableDevicePropVariantCollection list;caps.GetFunctionalObjects(ref g,out list);
    var rows=new Map();report["still"]=rows;
    foreach(string id in Strings(list)){
      IPortableDeviceKeyCollection keys; props.GetSupportedProperties(id,out keys);
      var supported=new HashSet<string>(Keys(keys));
      for(uint i=2;i<=27;i++){
        K k=Key(still,i);if(!supported.Contains(Code(k)))continue;
        Try("Still "+i,delegate{
          var sw=Stopwatch.StartNew();var v=Read(id,still,i);
          Map row=new Map();rows[i.ToString()]=row;
          row["ms"]=sw.Elapsed.TotalMilliseconds;
          if(i==2||i==6){string s=Text(v,still,i);if(Regex.IsMatch(s,i==2?@"^[0-9]{1,5}\s*[xX]\s*[0-9]{1,5}$":@"^[0-9]{1,10}:[0-9]{1,10}:[0-9]{1,10}$"))row["raw"]=s;}
          else if(i==3){Guid fmt;v.GetGuidValue(ref k,out fmt);row["raw"]=fmt.ToString();}
          else if(i==4)row["raw"]=Large(v,still,i);
          else if(i==16){int x;v.GetSignedIntegerValue(ref k,out x);row["raw"]=x;}
          else row["raw"]=Num(v,still,i);
          row["attributes"]=Describe(id,k);
        });
      }
      if(rows.Count>0)break;
    }
 }
 static void Collect() {
    Try("Still capture properties",Still);
    Try("Commands",delegate{IPortableDeviceKeyCollection k;caps.GetSupportedCommands(out k);report["commands"]=Keys(k);});
    Try("Properties",delegate{IPortableDeviceKeyCollection k;props.GetSupportedProperties("DEVICE",out k);report["keys"]=Keys(k);});
    Try("Image formats",delegate{var g=new Guid("ef2107d5-a52a-4243-a26b-62d4176d7603");
      IPortableDevicePropVariantCollection v; caps.GetSupportedFormats(ref g,out v); report["formats"]=Strings(v);});
    var desc=new Map();report["attributes"]=desc;
    foreach(uint n in new uint[]{3,4,5,6,8,15})Try("Attributes "+n,delegate{desc[n.ToString()]=Describe("DEVICE",Key(dev,n));});
    var cards=new List<Map>();report["storage"]=cards;
    Try("Storage",delegate{foreach(string id in Stores()){
      var card=new Map();cards.Add(card);
      foreach(uint n in new uint[]{4,5})Try(n==4?"Card capacity":"Card free bytes",delegate{card[n==4?"capacity":"free"]=Large(Read(id,storage,n),storage,n);});
      try{card["remaining_objects"]=Large(Read(id,storage,6),storage,6);}
      catch(COMException e){
        if(e.HResult!=unchecked((int)0x80070490))warnings.Add("Card object count 0x"+e.HResult.ToString("X8"));
      }
    }});
    var timings=new List<double>();report["read_ms"]=timings;
    for(int i=0;i<5;i++){
      var sw=Stopwatch.StartNew();V v;
      try{v=Read("DEVICE",dev,3,4,5,6,8,15);}catch(COMException e){
          if(report.ContainsKey("8")){warnings.Add("Interrupted read 0x"+e.HResult.ToString("X8"));break;}
          throw;
      }
      timings.Add(sw.Elapsed.TotalMilliseconds);
      if(i==0)foreach(uint n in new uint[]{3,4,5,6,8,15})Try("Device "+n,delegate{
        report[n.ToString()]=(n==3||n==6||n==8)?(object)Text(v,dev,n):Num(v,dev,n);
      });
    }
 }
 static void Photos(string wanted,bool picker){
   string model=Text(Read("DEVICE",dev,8),dev,8);
   if(!Regex.IsMatch(model.Trim(),@"^(Canon )?(EOS )?(Rebel T7|2000D|1500D|Kiss X90)$",RegexOptions.IgnoreCase))throw new InvalidDataException();
   var q=new Queue<string>(Stores());var seen=new HashSet<string>();var files=new List<Map>();
   int total=0;
   while(q.Count>0){
     var id=q.Dequeue();if(!seen.Add(id))continue;
     IEnumPortableDeviceObjectIDs it;content.EnumObjects(0,id,null,out it);
     while(true){
       uint n=0;string child;it.Next(1,out child,ref n);if(n==0)break;
       if(++total>30000)throw new InvalidDataException();
       var v=Read(child,obj,7,12,11,5);var k=Key(obj,7);Guid t;v.GetGuidValue(ref k,out t);
       if(t.ToString()=="27e2e392-a111-48e0-ab0c-e17705a05f85"){q.Enqueue(child);continue;}
       string name;try{name=Text(v,obj,12);}catch(COMException){continue;}
       if(!Regex.IsMatch(name,@"\.(jpe?g|cr2)$",RegexOptions.IgnoreCase))continue;
       ulong size=Large(v,obj,11);
       // WPD object IDs are session-scoped. Compare only persistent IDs across scans.
       string stable=Text(v,obj,5);
       if(String.IsNullOrWhiteSpace(stable))throw new InvalidDataException();
       string token=Digest(stable+"\n"+name);
       if(wanted==null){
         var entry=new Map{{"token",token},{"ext",Path.GetExtension(name).ToLowerInvariant()},{"bytes",size}};
         // Standard frame numbers are for the consent dialog only. Never return a path.
         if(picker && Regex.IsMatch(name,@"^(IMG_|_MG_)[0-9]{4}\.(jpe?g|cr2)$",RegexOptions.IgnoreCase))
           entry["frame"]=name.Substring(4,4);
         files.Add(entry);continue;
       }
       if(token!=wanted)continue;
       if(size!=expectedBytes)throw new InvalidDataException();
       if(size<1||size>134217728)throw new InvalidDataException();
       IPortableDeviceResources res;content.Transfer(out res);Devices.IStream stream;uint optimal=0;
       var key=Key("e81e79be-34f0-41bf-b53f-f1a06ae87842",0);
       var sw=Stopwatch.StartNew();
       res.GetStream(child,ref key,0,ref optimal,out stream);
       var src=(System.Runtime.InteropServices.ComTypes.IStream)stream;
       var bytes=new byte[65536];IntPtr got=Marshal.AllocCoTaskMem(4);
       try{using(var f=new FileStream("sample.tmp",FileMode.CreateNew,FileAccess.Write,FileShare.None)){
          while((ulong)f.Length<size){
            int ask=(int)Math.Min((ulong)bytes.Length,size-(ulong)f.Length);
            Marshal.WriteInt32(got,0);src.Read(bytes,ask,got);
            int count=Marshal.ReadInt32(got);if(count<=0||count>ask)throw new EndOfStreamException();
            f.Write(bytes,0,count);
          }
          if((ulong)f.Length!=size)throw new InvalidDataException();
       }}finally{Marshal.FreeCoTaskMem(got);}
       report["transfer_ms"]=sw.Elapsed.TotalMilliseconds;return;
     }
   }
   if(wanted!=null)throw new FileNotFoundException();
   report["files"]=files;
 }
 static ulong expectedBytes;
 static string Digest(string s){
    using(var sha=System.Security.Cryptography.SHA256.Create()){
      return Convert.ToBase64String(sha.ComputeHash(System.Text.Encoding.UTF8.GetBytes(s)));
    }
 }
 static void Run(string[] args){
   if(args.Length==1 && args[0]=="selftest"){
     var bag=(V)(object)new Types.PortableDeviceValuesClass();
     var key=Key(client,9);bag.SetUnsignedIntegerValue(ref key,0x80000000);
     var keys=(IPortableDeviceKeyCollection)(object)new Types.PortableDeviceKeyCollectionClass();
     keys.Add(ref key);
     report["ok"]=Num(bag,client,9)==0x80000000 && Keys(keys)[0]==Code(key);return;
   }
   var targets=new List<string>();int other=0;
   foreach(var id in Ids()){
     if(Regex.IsMatch(id,@"usb[#\\]vid_04a9&pid_32e1(?![0-9a-f])",RegexOptions.IgnoreCase))targets.Add(id);
     else if(Regex.IsMatch(id,"vid_04a9",RegexOptions.IgnoreCase))other++;
   }
   report["count"]=targets.Count;report["other"]=other;
   if(targets.Count!=1||args.Length==0||args[0]=="scan")return;
   if(args[0]=="get" && (args.Length!=4||!UInt64.TryParse(args[2],out expectedBytes)||args[3]!=Digest(targets[0])))throw new InvalidDataException();
   if(args[0]=="list"||args[0]=="pick"||args[0]=="collect")report["session"]=Digest(targets[0]);
   var d=new PortableDeviceClass();var info=(V)(object)new Types.PortableDeviceValuesClass();
   var access=Key(client,9);info.SetUnsignedIntegerValue(ref access,0x80000000);
   var name=Key(client,2);info.SetStringValue(ref name,"T7 USB Diagnostics");
   d.Open(targets[0],info);
   try{d.Content(out content);content.Properties(out props);d.Capabilities(out caps);
      if(args[0]=="collect")Collect();
      if(args[0]=="list"||args[0]=="pick")Photos(null,args[0]=="pick");
      if(args[0]=="get")Photos(args[1],false);
   }finally{d.Close();}
 }
 [MTAThread] static void Main(string[] args){
   try{Run(args);}catch(Exception e){report["error"]="0x"+e.HResult.ToString("X8");}
   report["warnings"]=warnings;
   Console.OutputEncoding=new System.Text.UTF8Encoding(false);
   Console.WriteLine(new JavaScriptSerializer{MaxJsonLength=8388608}.Serialize(report));
 }
}

