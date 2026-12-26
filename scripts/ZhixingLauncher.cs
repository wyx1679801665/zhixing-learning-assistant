using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;
class ZhixingLauncher {
    [STAThread] static int Main(string[] args) {
        var root = AppDomain.CurrentDomain.BaseDirectory;
        bool check = Array.IndexOf(args, "--check") >= 0;
        var python = Path.Combine(root, check ? @"runtime\python.exe" : @"runtime\pythonw.exe");
        var script = Path.Combine(root, check ? @"scripts\run.py" : @"scripts\browser-launch.pyw");
        var options = check ? " --check" : Array.IndexOf(args, "--lan") >= 0 ? " --lan" : "";
        try {
            var start = new ProcessStartInfo(python, "-I \"" + script + "\"" + options);
            start.WorkingDirectory = root;
            start.UseShellExecute = false;
            start.CreateNoWindow = true;
            if(check) start.EnvironmentVariables["ZHIXING_DATA"] = Path.Combine(Path.GetTempPath(), "Zhixing-Check-" + Guid.NewGuid());
            using (var child = Process.Start(start)) {
                if (!check) return 0;
                child.WaitForExit();
                return child.ExitCode;
            }
        } catch (Exception e) {
            if(!check) MessageBox.Show(e.Message, "知行启动失败");
            return 1;
        }
    }
}
