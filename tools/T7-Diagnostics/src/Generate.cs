using System;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;
class Generate : ITypeLibImporterNotifySink {
 [DllImport("oleaut32.dll",CharSet=CharSet.Unicode)] static extern int LoadTypeLibEx(string file,int kind,out ITypeLib lib);
 public Assembly ResolveRef(object o){return types;}
 Assembly types;
 public void ReportEvent(ImporterEventKind e,int c,string s){if(e!=ImporterEventKind.NOTIF_TYPECONVERTED)Console.WriteLine(s);}
 Assembly Make(string file,string name) {
 ITypeLib lib; Marshal.ThrowExceptionForHR(LoadTypeLibEx(Environment.SystemDirectory+"\\"+file+".dll",2,out lib));
 var a=new TypeLibConverter().ConvertTypeLibToAssembly(lib,name+".dll",TypeLibImporterFlags.ImportAsX64,this,null,null,name,null);
 a.Save(name+".dll");
 foreach(Type t in a.GetTypes()){Console.WriteLine(t.Name);foreach(var m in t.GetMethods()) Console.WriteLine(" "+m);}
 return a; }
 static void Main(){var g=new Generate();g.types=g.Make("PortableDeviceTypes","Types");g.Make("PortableDeviceApi","Devices");}
}
