using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Windows.Forms;
using System.Diagnostics;
using System.Reflection;
using VaTenThu;

class SafetyTests
{
    static int count;
    static void Check(bool value, string name)
    {
        if (!value) throw new Exception("FAIL: " + name);
        Console.WriteLine("PASS: " + name);
        count++;
    }
    static void Refuse(Action action, string name)
    {
        bool refused = false;
        try { action(); } catch (PatchException) { refused = true; }
        Check(refused, name);
    }
    static void NativeShortcut(string path, string target, string arguments)
    {
        object shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
        string temp = Path.Combine(Path.GetDirectoryName(path), "fixture-" + Guid.NewGuid().ToString("N") + ".lnk");
        object link = shell.GetType().InvokeMember("CreateShortcut", BindingFlags.InvokeMethod, null, shell, new object[] { temp });
        link.GetType().InvokeMember("TargetPath", BindingFlags.SetProperty, null, link, new object[] { target });
        link.GetType().InvokeMember("Arguments", BindingFlags.SetProperty, null, link, new object[] { arguments });
        link.GetType().InvokeMember("Save", BindingFlags.InvokeMethod, null, link, null);
        File.Move(temp, path);
    }
    [STAThread]
    static int Main(string[] args)
    {
        try
        {
            string root = Path.GetFullPath(args[0]);
            Directory.CreateDirectory(root);
            string desktop = Path.Combine(root, "Desktop");
            Directory.CreateDirectory(desktop);
            if (args.Length == 2 && args[1] == "--guard")
            {
                Check(MainForm.GameRunning(), "known game executable process detected");
                return 0;
            }
            if (args.Length >= 2 && args[1] == "--gui")
            {
                Application.EnableVisualStyles();
                Application.SetCompatibleTextRenderingDefault(false);
                Application.Run(new MainForm(Path.Combine(root, "Game"), desktop));
                return 0;
            }
            if (args.Length == 2 && args[1] == "--sleep") { System.Threading.Thread.Sleep(60000); return 0; }
            byte[] original = args.Length > 1 ? File.ReadAllBytes(args[1]) : Synthetic();
            string sha = Patcher.Sha256(original);
            string game = Path.Combine(root, "Game");
            string bin = Path.Combine(game, "Game", "Bin");
            Directory.CreateDirectory(bin);
            string source = Path.Combine(bin, "TS4_x64.exe"), output = Path.Combine(bin, Patcher.OutputName);
            File.WriteAllBytes(source, original);
            Check(MainForm.Candidates(game).Single() == source, "install root folder resolves Game/Bin");
            Check(MainForm.Candidates(Path.Combine(game, "Game")).Single() == source, "Game folder resolves Bin");
            Check(MainForm.Candidates(bin).Single() == source, "Bin folder resolves executable");
            Check(MainForm.Candidates(Path.Combine(root, "missing")).Length == 0, "invalid folder has no candidates");
            Refuse(() => Patcher.CreateCopy(Path.Combine(bin, "anything.exe")), "arbitrary source filename refused");
            Refuse(() => Patcher.Patch(new byte[10]), "non PE refused");
            Refuse(() => Patcher.Patch(original.Take(original.Length - 1).ToArray()), "truncated signature refused");
            Refuse(() => Patcher.Patch(original.Take(1000).ToArray()), "truncated sections refused");
            byte[] malformed = (byte[])original.Clone();
            int locale = Find(malformed, Encoding.Unicode.GetBytes("en^English^English^"));
            for (int p = locale; p + 1 < malformed.Length; p += 2) { malformed[p] = 65; malformed[p + 1] = 65; }
            Array.Copy(Encoding.Unicode.GetBytes("en^English^English^"), 0, malformed, locale, 36);
            Refuse(() => Patcher.Patch(malformed), "unterminated record refused");
            malformed = (byte[])original.Clone();
            malformed[locale + 36] = 88;
            Refuse(() => Patcher.Patch(malformed), "unexpected weekday refused");
            byte[] patched = Patcher.Patch(original);
            Refuse(() => Patcher.Patch(patched), "already patched input refused");
            File.WriteAllBytes(output, patched);
            Refuse(() => Patcher.CreateCopy(source), "identical Vietnamese output without receipt not adopted");
            Refuse(() => OwnedFiles.Remove(output, source), "locale marker alone never authorizes delete");
            Check(Patcher.Sha256(File.ReadAllBytes(output)) == Patcher.Sha256(patched), "unowned output unchanged after refusal");
            File.Delete(output);
            Check(Patcher.CreateCopy(source) == output && OwnedFiles.IsOwned(output, source), "owned copy created and read back");
            DateTime timestamp = File.GetLastWriteTimeUtc(output);
            Patcher.CreateCopy(source);
            Check(File.GetLastWriteTimeUtc(output) == timestamp, "second create is idempotent");
            string source2 = Path.Combine(root, "other", "TS4_x64.exe");
            Refuse(() => OwnedFiles.Remove(output, source2), "other installation cannot delete copy");
            byte[] changed = File.ReadAllBytes(output); changed[1000] ^= 1;
            File.WriteAllBytes(output, changed);
            Refuse(() => Patcher.CreateCopy(source), "changed owned output not overwritten");
            Refuse(() => OwnedFiles.Remove(output, source), "changed owned output not deleted");
            Check(File.ReadAllBytes(output)[1000] == changed[1000], "changed output preserved");
            File.WriteAllBytes(output, patched);
            Check(OwnedFiles.Remove(output, source), "owned output and receipt removed");
            Check(!File.Exists(output) && !File.Exists(output + ".vatenThu-receipt"), "remove leaves no owned output");
            Check(!OwnedFiles.Remove(output, source), "second remove is idempotent");
            Patcher.CreateCopy(source);
            byte[] newer = (byte[])original.Clone(); newer[1000000] ^= 1;
            File.WriteAllBytes(source, newer);
            Check(Patcher.CreateCopy(source) == output && Hash(output) == Patcher.Sha256(Patcher.Patch(newer)) && OwnedFiles.IsOwned(output, source), "own copy of an older game version is replaced");
            File.WriteAllBytes(source, original);
            OwnedFiles.Remove(output, source);
            Patcher.CreateCopy(source);
            File.Delete(output);
            Check(Patcher.CreateCopy(source) == output && OwnedFiles.IsOwned(output, source), "copy deleted by hand can be created again");
            OwnedFiles.Remove(output, source);
            string orphan = output + ".vatenThu-receipt";
            File.WriteAllText(orphan, "interrupted receipt");
            Refuse(() => Patcher.CreateCopy(source), "interrupted receipt is not overwritten");
            Check(!File.Exists(output), "refused interrupted operation creates no exe");
            File.Delete(orphan);
            string link = Path.Combine(desktop, Shortcuts.Name);
            NativeShortcut(link, source, "-w -nosound");
            string linkSha = Patcher.Sha256(File.ReadAllBytes(link));
            Refuse(() => Shortcuts.Create(output, source, "", desktop), "preexisting same-name shortcut not overwritten");
            Refuse(() => Shortcuts.Remove(source, desktop), "preexisting same-name shortcut not deleted");
            Check(Patcher.Sha256(File.ReadAllBytes(link)) == linkSha, "preexisting shortcut unchanged");
            Check(Shortcuts.ArgumentsOf(source, desktop) == "-w -nosound", "original shortcut arguments preserved");
            File.Delete(link);
            NativeShortcut(Path.Combine(desktop, "Existing player shortcut.lnk"), source, "-w");
            string existing = Path.Combine(desktop, "Existing player shortcut.lnk");
            string existingSha = Patcher.Sha256(File.ReadAllBytes(existing));
            Patcher.CreateCopy(source);
            Shortcuts.Create(output, source, "-w", desktop);
            Check(OwnedFiles.IsOwned(link, source), "new shortcut has matching receipt");
            Refuse(() => Shortcuts.Remove(source2, desktop), "other install cannot delete shortcut");
            byte[] linkBytes = File.ReadAllBytes(link); File.AppendAllText(link, "changed");
            Refuse(() => Shortcuts.Remove(source, desktop), "modified shortcut not deleted");
            File.WriteAllBytes(link, linkBytes);
            Check(Shortcuts.Remove(source, desktop), "owned shortcut removed");
            Check(Patcher.Sha256(File.ReadAllBytes(existing)) == existingSha, "other preexisting shortcut unchanged");
            OwnedFiles.Remove(output, source);
            InPlaceChecks(root, original);
            StatusChecks(root, original);
            Check(Patcher.Sha256(File.ReadAllBytes(source)) == sha, "original executable byte-identical throughout");
            Check(!Directory.GetFiles(root, "*.tmp", SearchOption.AllDirectories).Any(), "no partial temporary output remains");
            Console.WriteLine("TOTAL: " + count + " passed; 0 failed");
            return 0;
        }
        catch (Exception e) { Console.WriteLine(e); return 1; }
    }
    static string Hash(string path) { return Patcher.Sha256(File.ReadAllBytes(path)); }
    static bool NoTemp(string dir) { return !Directory.GetFiles(dir, "*.tmp").Any(); }
    static void Throws(Action action, string name)
    {
        bool threw = false;
        try { action(); } catch (Exception) { threw = true; }
        Check(threw, name);
    }
    static void InPlaceChecks(string root, byte[] original)
    {
        string dir = Path.Combine(root, "inplace", "Bin");
        Directory.CreateDirectory(dir);
        string exe = Path.Combine(dir, "TS4_x64.exe"), backup = exe + InPlace.BackupSuffix, receipt = exe + InPlace.ReceiptSuffix;
        string originalSha = Patcher.Sha256(original);
        byte[] expected = Patcher.Patch(original);
        int record = Find(original, Encoding.Unicode.GetBytes("en^English^English^"));
        // refusal by name
        string wrongName = Path.Combine(dir, "anything.exe");
        File.WriteAllBytes(wrongName, original);
        Refuse(() => InPlace.PatchInPlace(wrongName), "in-place refused when the name is not TS4_x64.exe");
        Refuse(() => InPlace.Restore(wrongName), "restore refused when the name is not TS4_x64.exe");
        Refuse(() => InPlace.DeleteStale(wrongName), "stale cleanup refused when the name is not TS4_x64.exe");
        Check(Hash(wrongName) == originalSha && !File.Exists(backup) && !File.Exists(receipt), "wrong-name refusal wrote nothing");
        File.Delete(wrongName);
        // foreign file at the backup name is never overwritten
        File.WriteAllBytes(exe, original);
        File.WriteAllText(backup, "player file");
        Refuse(() => InPlace.PatchInPlace(exe), "foreign file at the backup name refused");
        Check(File.ReadAllText(backup) == "player file" && Hash(exe) == originalSha && !File.Exists(receipt) && NoTemp(dir), "foreign backup name and exe untouched");
        File.Delete(backup);
        // patch ok
        Check(InPlace.PatchInPlace(exe) == exe, "in-place patch ok");
        byte[] now = File.ReadAllBytes(exe);
        int diff = 0, outside = 0;
        for (int i = 0; i < original.Length; i++)
            if (now[i] != original[i]) { diff++; if (i < record || i >= record + 700) outside++; }
        Check(now.Length == original.Length && diff == 249 && outside == 0, "in-place changes exactly 249 bytes, all inside the locale record");
        Check(Patcher.Sha256(now) == Patcher.Sha256(expected) && Patcher.IsPatched(now), "in-place result equals Patch() output");
        Check(Hash(backup) == originalSha, "backup is byte-identical to the original");
        string[] lines = File.ReadAllText(receipt).Replace("\r", "").Split('\n');
        DateTime utc;
        Check(lines[0] == "VaTenThu in-place receipt v1" && lines[1] == "OriginalSha256=" + originalSha &&
              lines[2] == "PatchedSha256=" + Patcher.Sha256(expected) &&
              lines[3] == "FileVersion=" + (System.Diagnostics.FileVersionInfo.GetVersionInfo(backup).FileVersion ?? "") &&
              lines[4].StartsWith("UtcTime=") && DateTime.TryParse(lines[4].Substring(8), out utc) && lines[4].EndsWith("Z"),
              "receipt records original SHA, patched SHA, FileVersion and UTC time");
        Check(NoTemp(dir), "no temporary file after in-place patch");
        // double patch
        Refuse(() => InPlace.PatchInPlace(exe), "double patch refused");
        Check(Patcher.Sha256(File.ReadAllBytes(exe)) == Patcher.Sha256(expected) && Hash(backup) == originalSha && NoTemp(dir), "double patch left exe and backup unchanged");
        // restore refusals
        string goodReceipt = File.ReadAllText(receipt);
        File.WriteAllText(receipt, goodReceipt.Replace("PatchedSha256=" + Patcher.Sha256(expected), "PatchedSha256=" + new string('A', 64)));
        Refuse(() => InPlace.Restore(exe), "restore refused when the receipt patched SHA does not match");
        File.WriteAllText(receipt, goodReceipt.Replace("OriginalSha256=" + originalSha, "OriginalSha256=" + new string('B', 64)));
        Refuse(() => InPlace.Restore(exe), "restore refused when the receipt original SHA does not match the backup");
        File.WriteAllText(receipt, "garbage");
        Refuse(() => InPlace.Restore(exe), "restore refused with a corrupt receipt");
        File.WriteAllText(receipt, goodReceipt);
        byte[] goodBackup = File.ReadAllBytes(backup), badBackup = (byte[])goodBackup.Clone(); badBackup[5000] ^= 1;
        File.WriteAllBytes(backup, badBackup);
        Refuse(() => InPlace.Restore(exe), "restore refused when the backup hash does not match");
        File.Delete(backup);
        Refuse(() => InPlace.Restore(exe), "restore refused when the backup is missing");
        File.WriteAllBytes(backup, goodBackup);
        byte[] tampered = File.ReadAllBytes(exe); tampered[5000] ^= 1; File.WriteAllBytes(exe, tampered);
        Refuse(() => InPlace.Restore(exe), "restore refused when the patched exe no longer matches the receipt");
        File.WriteAllBytes(exe, expected);
        Check(Hash(exe) == Patcher.Sha256(expected) && Hash(backup) == originalSha && File.ReadAllText(receipt) == goodReceipt && NoTemp(dir), "restore refusals changed nothing");
        // failure injection during restore
        InPlace.FailAt = "restore";
        Throws(() => InPlace.Restore(exe), "injected failure during restore");
        InPlace.FailAt = null;
        Check(Hash(exe) == Patcher.Sha256(expected) && Hash(backup) == originalSha && File.Exists(receipt) && NoTemp(dir), "failed restore keeps patched exe, backup and receipt, no temp");
        // restore ok
        Check(InPlace.Restore(exe) == exe && Hash(exe) == originalSha, "restore gives back the exact original bytes");
        Check(!File.Exists(backup) && !File.Exists(receipt) && NoTemp(dir), "restore removes backup and receipt, no temp");
        Refuse(() => InPlace.Restore(exe), "second restore refused (no receipt)");
        Check(!InPlace.DeleteStale(exe), "stale cleanup with nothing to clean returns false");
        // failures while patching
        foreach (string stage in new[] { "temp", "backup", "swap" })
        {
            InPlace.FailAt = stage;
            Throws(() => InPlace.PatchInPlace(exe), "injected failure at " + stage + " during patch");
            InPlace.FailAt = null;
            Check(Hash(exe) == originalSha && NoTemp(dir) && !File.Exists(backup) && !File.Exists(receipt),
                  "failure at " + stage + " leaves TS4_x64.exe byte-identical, no temp, no backup or receipt");
        }
        File.SetAttributes(exe, FileAttributes.ReadOnly);
        Throws(() => InPlace.PatchInPlace(exe), "read-only target makes patch fail");
        File.SetAttributes(exe, FileAttributes.Normal);
        Check(Hash(exe) == originalSha && NoTemp(dir) && !File.Exists(backup) && !File.Exists(receipt), "read-only failure leaves exe byte-identical, no temp, no backup or receipt");
        // ReplaceFile can fail after it removed the exe: the operation still ends with a working exe.
        // The hook only simulates that state (it deletes the exe, then throws); a real ReplaceFile failure is not produced here.
        InPlace.FailAt = "lost";
        Check(InPlace.PatchInPlace(exe) == exe && Hash(exe) == Patcher.Sha256(expected) && Hash(backup) == originalSha && NoTemp(dir), "exe lost during the patch swap is put back patched");
        Check(InPlace.Restore(exe) == exe && Hash(exe) == originalSha && !File.Exists(backup) && NoTemp(dir), "exe lost during the restore swap is put back original");
        InPlace.FailAt = "lost-for-good";
        Throws(() => InPlace.PatchInPlace(exe), "exe lost and not replaceable makes patch fail");
        InPlace.FailAt = null;
        Check(!File.Exists(exe) && Hash(backup) == originalSha && File.Exists(receipt), "backup and receipt survive a lost exe");
        Check(MainForm.Candidates(dir).Single() == exe, "folder with only the backup is still offered");
        Refuse(() => InPlace.PatchInPlace(exe), "patch refused while the exe is missing");
        byte[] keep = File.ReadAllBytes(backup); byte[] bad = (byte[])keep.Clone(); bad[5000] ^= 1;
        File.WriteAllBytes(backup, bad);
        Refuse(() => InPlace.Restore(exe), "missing exe is not restored from a backup that does not match the receipt");
        File.WriteAllBytes(backup, keep);
        Check(InPlace.Restore(exe) == exe && Hash(exe) == originalSha && !File.Exists(backup) && !File.Exists(receipt) && NoTemp(dir), "missing exe restored from the backup");
        // a damaged exe is never mistaken for an updated one, so its backup stays
        InPlace.PatchInPlace(exe);
        byte[] zeroed = (byte[])expected.Clone();
        Array.Clear(zeroed, record - 64, zeroed.Length - record + 64); // same size, valid headers
        foreach (byte[] cut in new[] { new byte[0], expected.Take(1000000).ToArray(), zeroed })
        {
            string length = cut == zeroed ? "zeroed, still " + cut.Length : cut.Length.ToString();
            File.WriteAllBytes(exe, cut);
            bool stale = false;
            try { InPlace.Restore(exe); } catch (StalePatchException) { stale = true; } catch (PatchException) { }
            Check(!stale, "damaged exe (" + length + " bytes) is not reported as updated");
            Refuse(() => InPlace.DeleteStale(exe), "backup cleanup refused for a damaged exe (" + length + " bytes)");
            Check(Hash(exe) == Patcher.Sha256(cut) && Hash(backup) == originalSha && File.Exists(receipt) && NoTemp(dir), "damaged exe, backup and receipt untouched");
        }
        File.Delete(exe);
        Check(InPlace.Restore(exe) == exe && Hash(exe) == originalSha, "after moving the damaged exe away the backup is restored");
        // another program replaces the exe between the check and the swap
        byte[] newerExe = (byte[])original.Clone(); newerExe[1000000] ^= 1;
        InPlace.BeforeSwap = () => File.WriteAllBytes(exe, newerExe);
        Refuse(() => InPlace.PatchInPlace(exe), "patch refused when the exe changed before the swap");
        Check(Hash(exe) == Patcher.Sha256(newerExe) && NoTemp(dir), "newer exe not overwritten by the patch");
        InPlace.BeforeSwap = null;
        File.Delete(backup); File.Delete(receipt); File.WriteAllBytes(exe, original);
        InPlace.PatchInPlace(exe);
        InPlace.BeforeSwap = () => File.WriteAllBytes(exe, newerExe);
        Refuse(() => InPlace.Restore(exe), "restore refused when the exe changed before the swap");
        Check(Hash(exe) == Patcher.Sha256(newerExe) && Hash(backup) == originalSha && NoTemp(dir), "newer exe not overwritten by the restore");
        File.Delete(exe);
        Refuse(() => InPlace.Restore(exe), "restore refused when a missing exe came back before the swap");
        Check(Hash(exe) == Patcher.Sha256(newerExe) && Hash(backup) == originalSha && NoTemp(dir), "returned exe not overwritten by the restore");
        InPlace.BeforeSwap = null;
        File.Delete(backup); File.Delete(receipt); File.WriteAllBytes(exe, original);
        // update scenario: patched exe replaced by a different unpatched original (game update or Repair)
        InPlace.PatchInPlace(exe);
        byte[] updated = (byte[])original.Clone();
        int flip = 1000000;
        if (flip >= record - 8 && flip < record + 700) flip += 100000;
        updated[flip] ^= 1;
        string updatedSha = Patcher.Sha256(updated);
        File.WriteAllBytes(exe, updated);
        Check(Hash(backup) == originalSha, "after the simulated update the old backup is still the old original");
        Refuse(() => InPlace.Restore(exe), "restore on an updated unpatched exe reports it is already unpatched");
        Check(Hash(exe) == updatedSha && Hash(backup) == originalSha, "that refusal changed nothing");
        InPlace.FailAt = "temp";
        Throws(() => InPlace.PatchInPlace(exe), "injected failure while patching the updated exe");
        InPlace.FailAt = null;
        Check(Hash(exe) == updatedSha && Hash(backup) == originalSha && NoTemp(dir), "stale backup kept until the new patch is built and verified");
        InPlace.FailAt = "backup";
        Throws(() => InPlace.PatchInPlace(exe), "injected failure after the older backup was refreshed");
        InPlace.FailAt = null;
        Check(Hash(exe) == updatedSha && Hash(backup) == updatedSha && NoTemp(dir), "that failure keeps the updated exe and its new backup");
        Check(InPlace.PatchInPlace(exe) == exe && Hash(backup) == updatedSha, "after update, patching again refreshes the backup to the new original");
        Check(Patcher.Sha256(File.ReadAllBytes(exe)) == Patcher.Sha256(Patcher.Patch(updated)) && File.ReadAllText(receipt).Contains("OriginalSha256=" + updatedSha) && NoTemp(dir), "updated exe patched and receipt refreshed");
        Check(InPlace.Restore(exe) == exe && Hash(exe) == updatedSha, "restore after refresh gives back the updated original");
        // stale cleanup: update after patch, then delete only the tool's backup and receipt
        InPlace.PatchInPlace(exe);
        File.WriteAllBytes(exe, original);
        Refuse(() => InPlace.PatchInPlace(Path.Combine(dir, "x", "TS4_x64.exe")), "missing exe refused");
        Check(InPlace.DeleteStale(exe) && !File.Exists(backup) && !File.Exists(receipt) && Hash(exe) == originalSha, "stale cleanup removes only the backup and receipt");
        InPlace.PatchInPlace(exe);
        Refuse(() => InPlace.DeleteStale(exe), "stale cleanup refused while the exe is patched");
        Check(File.Exists(backup) && File.Exists(receipt), "refused cleanup kept the backup and receipt");
        InPlace.Restore(exe);
        Check(Hash(exe) == originalSha && NoTemp(dir) && Directory.GetFiles(dir).Length == 1, "in-place scenarios end with only the original exe");
    }
    static void StatusChecks(string root, byte[] original)
    {
        string dir = Path.Combine(root, "status");
        Directory.CreateDirectory(dir);
        string exe = Path.Combine(dir, "TS4_x64.exe"), backup = exe + InPlace.BackupSuffix;
        Action<string, string> says = (start, name) => Check(InPlace.Status(exe).StartsWith(start), "status: " + name + " (" + InPlace.Status(exe) + ")");
        says("Không thấy", "no exe");
        File.WriteAllBytes(exe, original);
        says("Chưa vá: thứ", "original exe");
        File.WriteAllText(backup, "player file");
        says("Chưa vá. Cạnh game có file", "a foreign backup file is not an earlier patch");
        File.Delete(backup);
        string copy = Patcher.CreateCopy(exe);
        says("File gốc chưa vá. Bản sao", "patched copy of this version");
        File.WriteAllBytes(copy, original);
        says("Bản sao đã vá TS4_x64_vi_weekdays.exe không khớp", "copy of another version");
        foreach (string file in Directory.GetFiles(dir, Patcher.OutputName + "*")) File.Delete(file);
        InPlace.PatchInPlace(exe);
        says("Đã vá: thứ trong game hiện tiếng Việt. Không cần", "patched exe");
        string receipt = exe + InPlace.ReceiptSuffix, goodReceipt = File.ReadAllText(receipt);
        File.WriteAllText(receipt, "garbage");
        says("Không vá được: Biên nhận", "corrupt receipt");
        File.WriteAllText(receipt, goodReceipt);
        File.Move(backup, backup + "x");
        says("Đã vá: thứ trong game hiện tiếng Việt. Không còn bản gốc", "patched exe, backup gone");
        File.Move(backup + "x", backup);
        using (new FileStream(exe, FileMode.Open, FileAccess.Read, FileShare.Read)) says("Đã vá", "exe held open by the running game");
        using (new FileStream(exe, FileMode.Open, FileAccess.ReadWrite, FileShare.ReadWrite | FileShare.Delete)) says("Đã vá", "exe opened for writing by a launcher");
        using (new FileStream(exe, FileMode.Open, FileAccess.ReadWrite, FileShare.None)) says("Chưa đọc được", "exe locked by an update");
        byte[] patched = File.ReadAllBytes(exe);
        File.WriteAllBytes(exe, original);
        says("Chưa vá: game đã cập nhật", "exe replaced by an update");
        File.WriteAllBytes(exe, original.Take(3000).ToArray());
        says("Không vá được", "damaged exe");
        byte[] unknown = (byte[])original.Clone();
        unknown[Find(original, Encoding.Unicode.GetBytes("en^English^English^"))] ^= 1;
        File.WriteAllBytes(exe, unknown);
        says("Không vá được: Không tìm thấy", "unsupported version");
        File.WriteAllBytes(exe, patched.Take(patched.Length - 100).ToArray());
        says("Không vá được", "patched exe cut short");
        File.Delete(exe);
        says("Mất TS4_x64.exe", "exe gone, backup kept");
        File.WriteAllBytes(exe, patched);
        InPlace.Restore(exe);
        Check(Hash(exe) == Patcher.Sha256(original) && Directory.GetFiles(dir).Length == 1, "status only reads");
    }
    /// <summary>A small x64 PE that holds only the locale record the patcher looks for, so the checks need no game file.</summary>
    static byte[] Synthetic()
    {
        const int size = 0x200000, pe = 0x80, section = pe + 264, record = 0x50000, cert = 0x400 + size;
        byte[] b = new byte[cert + 512];
        Action<int, int> int32 = (at, value) => BitConverter.GetBytes(value).CopyTo(b, at);
        Action<int, int> int16 = (at, value) => BitConverter.GetBytes((ushort)value).CopyTo(b, at);
        for (int i = 0x400; i < cert; i += 7) b[i] = (byte)(0x41 + i % 23);
        b[0] = (byte)'M'; b[1] = (byte)'Z'; int32(60, pe); int32(pe, 0x4550);
        int16(pe + 4, 0x8664); int16(pe + 6, 1); int16(pe + 20, 240); int16(pe + 24, 0x20b);
        int32(pe + 24 + 60, 0x400); int32(pe + 24 + 144, cert); int32(pe + 24 + 148, 512);
        Encoding.ASCII.GetBytes(".data").CopyTo(b, section);
        int32(section + 8, size); int32(section + 12, 0x1000); int32(section + 16, size); int32(section + 20, 0x400);
        byte[] locale = Encoding.Unicode.GetBytes("en^English^English^Monday,Tuesday,Wednesday,Thursday,Friday,Saturday,Sunday^" +
            "Mon.,Tue.,Wed.,Thur.,Fri.,Sat.,Sun.^January,February,March,April,May,June,July,August,September,October,November,December^" +
            "Jan.,Feb.,Mar.,Apr.,May,June,July,Aug.,Sept.,Oct.,Nov.,Dec.^0^%f %l^^2^");
        Array.Clear(b, record - 8, locale.Length + 16);
        locale.CopyTo(b, record);
        return b;
    }
    static int Find(byte[] data, byte[] needle)
    {
        for (int i = 0; i <= data.Length - needle.Length; i++)
        {
            int j = 0; while (j < needle.Length && data[i + j] == needle[j]) j++;
            if (j == needle.Length) return i;
        }
        throw new Exception("fixture missing locale");
    }
}
