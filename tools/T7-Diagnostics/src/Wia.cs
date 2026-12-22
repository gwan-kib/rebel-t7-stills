using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Text.RegularExpressions;
using System.Web.Script.Serialization;
using Map=System.Collections.Generic.Dictionary<string,object>;

class Wia {
 static bool Number(object v){return v is int||v is short||v is ushort||v is uint||v is byte||v is long||v is double||v is float;}
 static Map report=new Map();
 static void Run(){
    dynamic manager=Activator.CreateInstance(Type.GetTypeFromProgID("WIA.DeviceManager",true));
    var valid=new List<object>();
    foreach(dynamic info in manager.DeviceInfos){
      if((int)info.Type!=2)continue;
      foreach(dynamic prop in info.Properties){
        if((int)prop.PropertyID==7 && Regex.IsMatch(((string)prop.Value).Trim(),@"^(Canon )?(EOS )?(Rebel T7|2000D|1500D|Kiss X90)$",RegexOptions.IgnoreCase)){
          valid.Add(info);break;
        }
      }
    }
    if(valid.Count!=1){report["missing"]=true;return;}
    dynamic camera=((dynamic)valid[0]).Connect();
    var rows=new List<Map>();report["rows"]=rows;
    foreach(dynamic p in camera.Properties){
      int id=p.PropertyID;
      if(id!=1026 && id!=1027 && (id<2050||id>2089))continue;
      Map r=new Map{{"id",id}};rows.Add(r);
      try{
        r["type"]=(int)p.Type;r["write"]=!(bool)p.IsReadOnly;
        var sw=Stopwatch.StartNew();object val=p.Value;r["ms"]=sw.Elapsed.TotalMilliseconds;
        if(Number(val)||id==1026 && val is string)r["raw"]=val;
        else if(val is string && Regex.IsMatch((string)val,@"^\d{1,5}\s*[xX/]\s*\d{1,5}$"))r["raw"]=val;
        int kind=p.SubType;
        if(kind==1)r["supported"]=new Map{{"min",p.SubTypeMin},{"max",p.SubTypeMax},{"step",p.SubTypeStep}};
        if(kind==2||kind==3){
          List<object> options=new List<object>();
          foreach(object option in p.SubTypeValues)if(Number(option)&&options.Count<1024)options.Add(option);
          r["supported"]=options;
        }
      }catch(Exception e){r["detail"]="0x"+e.HResult.ToString("X8");}
    }
 }
 [STAThread] static void Main(){
   try{Run();}catch(Exception e){report["error"]="0x"+e.HResult.ToString("X8");}
   Console.OutputEncoding=new System.Text.UTF8Encoding(false);
   Console.WriteLine(new JavaScriptSerializer().Serialize(report));
 }
}
