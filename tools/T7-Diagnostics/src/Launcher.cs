using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;
class Start {
 [STAThread] static int Main(string[] args){
   var dir=AppDomain.CurrentDomain.BaseDirectory;
   try{
     string options=args.Length==1&&args[0]=="--check"?" --check":"";
     var p=new ProcessStartInfo(Path.Combine(dir,@"runtime\pythonw.exe"),"-I -B \""+Path.Combine(dir,@"src\app.py")+"\""+options);
     p.WorkingDirectory=dir;p.UseShellExecute=false;
     var app=Process.Start(p);app.WaitForExit();
     if(app.ExitCode==0||options!="")return app.ExitCode;
   }catch(Exception){}
   MessageBox.Show("Keep the runtime, bin, docs and src folders beside the launcher. See README.md for repair steps.","T7 Diagnostics");return 1;
 }
}
