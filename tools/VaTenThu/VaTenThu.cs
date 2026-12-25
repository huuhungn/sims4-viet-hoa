// Sims 4 weekday-name patcher: patches the built-in English locale record of TS4_x64.exe so it shows Vietnamese
// weekday names, either in place (original saved beside it, restorable) or as a COPY beside the original.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Windows.Forms;
using Microsoft.Win32;

// File properties shown by Windows; the build is attested by GitHub Actions (see README, "Verifying downloads").
[assembly: System.Reflection.AssemblyTitle("VaTenThu - Vietnamese weekday names for The Sims 4")]
[assembly: System.Reflection.AssemblyDescription("Patches the weekday name table in TS4_x64.exe. Source: https://github.com/huuhungn/sims4-viet-hoa")]
[assembly: System.Reflection.AssemblyCompany("huuhungn fan project, not affiliated with Electronic Arts")]
[assembly: System.Reflection.AssemblyProduct("SimsVietHoa")]
[assembly: System.Reflection.AssemblyCopyright("MIT licence")]
[assembly: System.Reflection.AssemblyVersion("3.1.0.0")]
[assembly: System.Reflection.AssemblyFileVersion("3.1.0.0")]


namespace VaTenThu
{
    public class PatchException : Exception
    {
        public PatchException(string message) : base(message) { }
    }

    public static class Patcher
    {
        public const string OutputName = "TS4_x64_vi_weekdays.exe";
        const string Prefix = "en^English^English^";
        const string EnLong = "Monday,Tuesday,Wednesday,Thursday,Friday,Saturday,Sunday";
        const string EnShort = "Mon.,Tue.,Wed.,Thur.,Fri.,Sat.,Sun.";
        const string ViLong = "Thứ Hai,Thứ Ba,Thứ Tư,Thứ Năm,Thứ Sáu,Thứ Bảy,Chủ Nhật";
        const string ViShort = "T2,T3,T4,T5,T6,T7,CN";

        static List<int> FindAll(byte[] data, byte[] needle)
        {
            var hits = new List<int>();
            for (int i = 0; i <= data.Length - needle.Length; i++)
            {
                if (data[i] != needle[0]) continue;
                int j = 1;
                while (j < needle.Length && data[i + j] == needle[j]) j++;
                if (j == needle.Length) hits.Add(i);
            }
            return hits;
        }

        static int RecordEnd(byte[] data, int start)
        {
            int end = start;
            while (end + 1 < data.Length && !(data[end] == 0 && data[end + 1] == 0)) end += 2;
            if (end + 1 >= data.Length || end - start > 4096)
                throw new PatchException("Bảng ngôn ngữ bị cắt hoặc không hợp lệ. Không ghi file.");
            return end;
        }

        internal static void ValidatePe(byte[] data)
        {
            if (data.Length < 64 || data[0] != 'M' || data[1] != 'Z')
                throw new PatchException("Không phải file thực thi Windows hợp lệ.");
            long pe = BitConverter.ToUInt32(data, 60);
            if (pe > data.Length - 264 || BitConverter.ToUInt32(data, (int)pe) != 0x4550 ||
                BitConverter.ToUInt16(data, (int)pe + 4) != 0x8664 ||
                BitConverter.ToUInt16(data, (int)pe + 20) != 240 ||
                BitConverter.ToUInt16(data, (int)pe + 24) != 0x20b)
                throw new PatchException("Cấu trúc PE x64 chưa được hỗ trợ hoặc bị hỏng.");
            int sections = BitConverter.ToUInt16(data, (int)pe + 6), table = (int)pe + 264;
            if (sections == 0 || sections > 96 || (long)table + sections * 40 > data.Length)
                throw new PatchException("Bảng phân đoạn PE bị cắt hoặc không hợp lệ.");
            long end = BitConverter.ToUInt32(data, (int)pe + 24 + 60);
            for (int i = 0; i < sections; i++)
            {
                int entry = table + i * 40;
                long size = BitConverter.ToUInt32(data, entry + 16), offset = BitConverter.ToUInt32(data, entry + 20);
                if (size > 0 && (offset < table + sections * 40 || offset + size > data.Length))
                    throw new PatchException("Dữ liệu phân đoạn PE bị cắt hoặc không hợp lệ.");
                end = Math.Max(end, offset + size);
            }
            long cert = BitConverter.ToUInt32(data, (int)pe + 24 + 144);
            long certSize = BitConverter.ToUInt32(data, (int)pe + 24 + 148);
            if ((cert == 0) != (certSize == 0) || (certSize > 0 && (cert < end || certSize < 8 || cert + certSize > data.Length)))
                throw new PatchException("Bảng chữ ký PE bị cắt hoặc không hợp lệ.");
            if (Math.Max(end, cert + certSize) != data.Length)
                throw new PatchException("Kích thước file không khớp PE. Phiên bản này chưa được hỗ trợ.");
        }

        /// <summary>Detects the locale marker, not file ownership.</summary>
        public static bool IsPatched(byte[] data)
        {
            return FindAll(data, Encoding.Unicode.GetBytes(Prefix + ViLong + "^")).Count == 1;
        }

        /// <summary>Returns a patched copy; throws PatchException when the record is not exactly as expected.</summary>
        public static byte[] Patch(byte[] data)
        {
            ValidatePe(data);
            if (IsPatched(data))
                throw new PatchException("File này đã là bản vá rồi. Hãy chọn file TS4_x64.exe gốc.");
            var hits = FindAll(data, Encoding.Unicode.GetBytes(Prefix));
            if (hits.Count != 1)
                throw new PatchException("Không tìm thấy đúng một bảng tên thứ tiếng Anh trong file (" + hits.Count +
                    " chỗ). Phiên bản game này chưa được hỗ trợ; không có file nào bị thay đổi.");
            int start = hits[0], end = RecordEnd(data, start);
            string[] fields = Encoding.Unicode.GetString(data, start, end - start).Split('^');
            if (start % 2 != 0 || fields.Length != 12 || fields[3] != EnLong || fields[4] != EnShort ||
                fields[5] != "January,February,March,April,May,June,July,August,September,October,November,December" ||
                fields[6] != "Jan.,Feb.,Mar.,Apr.,May,June,July,Aug.,Sept.,Oct.,Nov.,Dec." ||
                fields[7] != "0" || fields[8] != "%f %l" || fields[9] != "" || fields[10] != "2" || fields[11] != "")
                throw new PatchException("Bảng tên thứ trong file khác với dạng công cụ biết. Không có file nào bị thay đổi.");
            fields[3] = ViLong;
            fields[4] = ViShort;
            byte[] record = Encoding.Unicode.GetBytes(string.Join("^", fields));
            if (record.Length > end - start)
                throw new PatchException("Bản ghi mới dài hơn chỗ trống trong file. Không có file nào bị thay đổi.");
            var output = (byte[])data.Clone();
            Array.Copy(record, 0, output, start, record.Length);
            for (int i = start + record.Length; i < end; i++) output[i] = 0;
            // Everything outside the record is byte-identical, and the record reads back as written.
            for (int i = 0; i < data.Length; i++)
                if ((i < start || i >= end) && output[i] != data[i]) throw new PatchException("Lỗi kiểm tra nội bộ (ngoài bản ghi).");
            if (!IsPatched(output)) throw new PatchException("Lỗi kiểm tra nội bộ (đọc lại bản ghi).");
            return output;
        }

        public static string CreateCopy(string source)
        {
            source = Path.GetFullPath(source);
            if (!string.Equals(Path.GetFileName(source), "TS4_x64.exe", StringComparison.OrdinalIgnoreCase))
                throw new PatchException("Chỉ chọn file TS4_x64.exe gốc trong thư mục game.");
            OwnedFiles.CheckPath(source);
            if (MainForm.GameRunning()) throw new PatchException("The Sims 4 đang chạy. Hãy thoát game rồi thử lại.");
            string output = Path.Combine(Path.GetDirectoryName(source), OutputName);
            using (var stream = new FileStream(source, FileMode.Open, FileAccess.Read, FileShare.Read))
            {
                if (stream.Length > 512L * 1024 * 1024) throw new PatchException("File quá lớn; phiên bản chưa được hỗ trợ.");
                using (var memory = new MemoryStream())
                {
                    stream.CopyTo(memory);
                    OwnedFiles.Create(output, source, Patch(memory.ToArray()));
                }
            }
            return output;
        }

        public static string Sha256(byte[] data)
        {
            using (var sha = SHA256.Create())
                return BitConverter.ToString(sha.ComputeHash(data)).Replace("-", "");
        }
    }

    static class OwnedFiles
    {
        const string Header = "VaTenThu receipt v1";

        public static void CheckPath(string path)
        {
            for (string p = Path.GetFullPath(path); !string.IsNullOrEmpty(p); p = Path.GetDirectoryName(p))
                if ((File.Exists(p) || Directory.Exists(p)) && (File.GetAttributes(p) & FileAttributes.ReparsePoint) != 0)
                    throw new PatchException("Không thao tác qua liên kết thư mục/file: " + p);
        }

        static string Receipt(string path, string source, byte[] data)
        {
            return Header + "\n" + Path.GetFullPath(source) + "\n" + Patcher.Sha256(data) + "\n";
        }

        public static bool IsOwned(string path, string source)
        {
            CheckPath(path);
            CheckPath(path + ".vatenThu-receipt");
            return File.Exists(path) && File.Exists(path + ".vatenThu-receipt") &&
                File.ReadAllText(path + ".vatenThu-receipt") == Receipt(path, source, File.ReadAllBytes(path));
        }

        public static void AtomicCreate(string path, byte[] data)
        {
            CheckPath(path);
            string temp = path + "." + Guid.NewGuid().ToString("N") + ".tmp";
            try
            {
                using (var stream = new FileStream(temp, FileMode.CreateNew, FileAccess.Write, FileShare.None))
                {
                    stream.Write(data, 0, data.Length);
                    stream.Flush(true);
                }
                if (Patcher.Sha256(File.ReadAllBytes(temp)) != Patcher.Sha256(data))
                    throw new PatchException("Đọc lại file tạm không khớp. Không ghi file đích.");
                File.Move(temp, path); // Never replace an existing destination, including a racing writer.
            }
            finally { if (File.Exists(temp)) File.Delete(temp); }
        }

        public static bool Create(string path, string source, byte[] data)
        {
            CheckPath(path);
            string receipt = path + ".vatenThu-receipt";
            CheckPath(receipt);
            if (!File.Exists(path) && File.Exists(receipt) &&
                File.ReadAllText(receipt).StartsWith(Header + "\n" + Path.GetFullPath(source) + "\n", StringComparison.Ordinal))
                File.Delete(receipt); // our own receipt, its copy was deleted by hand
            if (File.Exists(path) || File.Exists(receipt) || Directory.Exists(path) || Directory.Exists(receipt))
            {
                if (!IsOwned(path, source))
                    throw new PatchException("Đã có file hoặc biên nhận không khớp: " + path +
                        ". Không ghi đè; hãy kiểm tra và chuyển file đó sang nơi khác.");
                if (Patcher.Sha256(File.ReadAllBytes(path)) == Patcher.Sha256(data)) return false;
                Remove(path, source); // our own copy of an older game version
            }
            // A crash between these commits leaves an unowned file, which subsequent runs refuse to change.
            AtomicCreate(path, data);
            AtomicCreate(receipt, Encoding.UTF8.GetBytes(Receipt(path, source, data)));
            if (!IsOwned(path, source)) throw new PatchException("File đã tạo nhưng kiểm tra biên nhận thất bại. Không tự xoá.");
            return true;
        }

        public static bool Remove(string path, string source)
        {
            CheckPath(path);
            if (!File.Exists(path)) return false;
            if (!IsOwned(path, source)) throw new PatchException("Không xác minh được file do công cụ tạo: " + path + ". Giữ nguyên.");
            File.Delete(path);
            File.Delete(path + ".vatenThu-receipt");
            return true;
        }
    }

    public class StalePatchException : PatchException
    {
        public StalePatchException(string message) : base(message) { }
    }

    /// <summary>
    /// Patch TS4_x64.exe itself. Order is crash safe: the original is saved first, the receipt second, and the single
    /// atomic swap of the exe last, so at any crash point the exe is either the untouched original or the verified patch.
    /// </summary>
    public static class InPlace
    {
        public const string ExeName = "TS4_x64.exe";
        public const string BackupSuffix = ".vatenThu-original";
        public const string ReceiptSuffix = ".vatenThu-inplace-receipt";
        const string Header = "VaTenThu in-place receipt v1";
        internal static string FailAt = null; // test hook: throws IOException at the named step
        internal static Action BeforeSwap = null; // test hook: another program acting just before the swap

        sealed class Receipt { public string Original, Patched; }

        static void Fail(string step)
        {
            if (FailAt == step) throw new IOException("injected failure at " + step);
        }

        static string Prepare(string exe, bool mayBeMissing = false)
        {
            exe = Path.GetFullPath(exe);
            if (!string.Equals(Path.GetFileName(exe), ExeName, StringComparison.OrdinalIgnoreCase))
                throw new PatchException("Chỉ chọn file TS4_x64.exe trong thư mục game.");
            OwnedFiles.CheckPath(exe);
            OwnedFiles.CheckPath(exe + BackupSuffix);
            OwnedFiles.CheckPath(exe + ReceiptSuffix);
            if (MainForm.GameRunning()) throw new PatchException("The Sims 4 đang chạy. Hãy thoát game rồi thử lại.");
            if (!File.Exists(exe) && !mayBeMissing)
                throw new PatchException("Không thấy file: " + exe +
                    (File.Exists(exe + BackupSuffix) ? ". Vẫn còn bản gốc đã lưu: bấm Khôi phục exe gốc." : ""));
            return exe;
        }

        static byte[] ReadExe(string path)
        {
            using (var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read))
            {
                if (stream.Length > 512L * 1024 * 1024) throw new PatchException("File quá lớn; phiên bản chưa được hỗ trợ.");
                using (var memory = new MemoryStream()) { stream.CopyTo(memory); return memory.ToArray(); }
            }
        }

        static string Field(string[] lines, string key)
        {
            foreach (string line in lines)
                if (line.StartsWith(key + "=", StringComparison.Ordinal)) return line.Substring(key.Length + 1);
            return null;
        }

        static Receipt ReadReceipt(string path)
        {
            if (!File.Exists(path)) return null;
            string[] lines = File.ReadAllText(path).Replace("\r", "").Split('\n');
            var receipt = new Receipt { Original = Field(lines, "OriginalSha256"), Patched = Field(lines, "PatchedSha256") };
            if (lines[0] != Header || receipt.Original == null || receipt.Patched == null ||
                receipt.Original.Length != 64 || receipt.Patched.Length != 64)
                throw new PatchException("Biên nhận vá trực tiếp bị hỏng: " + path + ". Giữ nguyên mọi file; hãy kiểm tra thủ công.");
            return receipt;
        }

        static string WriteTemp(string dest, byte[] data, List<string> temps)
        {
            string temp = dest + "." + Guid.NewGuid().ToString("N") + ".tmp";
            temps.Add(temp);
            using (var stream = new FileStream(temp, FileMode.CreateNew, FileAccess.Write, FileShare.None))
            {
                stream.Write(data, 0, data.Length);
                stream.Flush(true);
            }
            if (Patcher.Sha256(File.ReadAllBytes(temp)) != Patcher.Sha256(data))
                throw new PatchException("Đọc lại file tạm không khớp. Không ghi file đích.");
            return temp;
        }

        static void Publish(string temp, string dest, List<string> temps)
        {
            if (File.Exists(dest)) File.Replace(temp, dest, null); else File.Move(temp, dest);
            temps.Remove(temp);
        }

        /// <summary>Puts the verified temp file at the exe's name. ReplaceFile can fail after it has already removed the old
        /// exe (ERROR_UNABLE_TO_MOVE_REPLACEMENT); the temp file is then moved into the empty place.</summary>
        static void Swap(string temp, string exe, List<string> temps)
        {
            try
            {
                if (FailAt == "lost" || FailAt == "lost-for-good") File.Delete(exe); // test hook for that error
                Fail("lost");
                Fail("lost-for-good");
                File.Replace(temp, exe, null);
            }
            catch (Exception)
            {
                if (File.Exists(exe) || FailAt == "lost-for-good") throw;
                File.Move(temp, exe);
            }
            temps.Remove(temp);
        }

        /// <summary>A damaged exe is not an updated one: the backup may be the only good copy, so it stays.
        /// Only an exe that could be patched again counts as intact; damage outside the headers and the weekday table is not detected.</summary>
        static void CheckIntact(byte[] exe)
        {
            try { Patcher.Patch(exe); }
            catch (PatchException)
            {
                throw new PatchException("TS4_x64.exe hiện tại bị hỏng hoặc có cấu trúc lạ. File sao lưu được giữ nguyên. " + MoveAway);
            }
        }

        const string MoveAway = "Muốn lấy lại bản gốc đã lưu: chuyển TS4_x64.exe hiện tại sang nơi khác rồi bấm lại Khôi phục exe gốc. Nếu game đã cập nhật sau lần vá thì dùng Repair của launcher.";

        static bool Holds(string path, string sha)
        {
            try { return File.Exists(path) && Patcher.Sha256(File.ReadAllBytes(path)) == sha; }
            catch (IOException) { return false; }
            catch (UnauthorizedAccessException) { return false; }
        }

        public static string PatchInPlace(string exe)
        {
            exe = Prepare(exe);
            string backup = exe + BackupSuffix, receiptPath = exe + ReceiptSuffix;
            byte[] original = ReadExe(exe);
            if (Patcher.IsPatched(original))
                throw new PatchException("TS4_x64.exe đã được vá rồi. Không ghi gì thêm. Muốn trả về bản gốc, bấm Khôi phục exe gốc.");
            byte[] patched = Patcher.Patch(original);
            string originalSha = Patcher.Sha256(original), patchedSha = Patcher.Sha256(patched);
            string version = FileVersionInfo.GetVersionInfo(exe).FileVersion ?? "";
            Receipt old = ReadReceipt(receiptPath);
            bool hadBackup = File.Exists(backup), writeBackup = true;
            if (hadBackup)
            {
                string backupSha = Patcher.Sha256(File.ReadAllBytes(backup));
                if (backupSha == originalSha) writeBackup = false; // left by an interrupted earlier run
                else if (old == null || old.Original != backupSha)
                    throw new PatchException("Đã có file " + Path.GetFileName(backup) + " không khớp biên nhận (file của bạn, hoặc còn lại từ một lần vá bị ngắt giữa chừng). Không ghi đè; hãy chuyển file đó sang nơi khác rồi thử lại.");
            }
            string receiptText = Header + "\nOriginalSha256=" + originalSha + "\nPatchedSha256=" + patchedSha +
                "\nFileVersion=" + version + "\nUtcTime=" + DateTime.UtcNow.ToString("o") + "\n";
            var temps = new List<string>();
            bool swapped = false;
            try
            {
                string tempExe = WriteTemp(exe, patched, temps);
                Fail("temp");
                // A stale backup (game updated or repaired) is replaced only now, after the new patch is built and verified.
                if (writeBackup) Publish(WriteTemp(backup, original, temps), backup, temps);
                Fail("backup");
                Publish(WriteTemp(receiptPath, Encoding.UTF8.GetBytes(receiptText), temps), receiptPath, temps);
                Fail("swap");
                if (BeforeSwap != null) BeforeSwap();
                if (!Holds(exe, originalSha))
                    throw new PatchException("TS4_x64.exe vừa bị chương trình khác thay đổi hoặc đang bị khoá. Không vá; hãy đợi game cập nhật xong rồi thử lại.");
                Swap(tempExe, exe, temps);
                swapped = true;
                if (Patcher.Sha256(File.ReadAllBytes(exe)) != patchedSha)
                    throw new PatchException("Đọc lại TS4_x64.exe sau khi vá không khớp. Hãy bấm Khôi phục exe gốc.");
            }
            catch (Exception)
            {
                // The backup may go only while the original exe is still in place; otherwise it is the player's last copy.
                if (!swapped && Holds(exe, originalSha))
                {
                    if (!hadBackup && File.Exists(backup)) File.Delete(backup);
                    if (old == null && File.Exists(receiptPath)) File.Delete(receiptPath);
                }
                throw;
            }
            finally { foreach (string temp in temps) if (File.Exists(temp)) File.Delete(temp); }
            return exe;
        }

        /// <summary>Also works when the exe is gone (deleted or quarantined), as long as the backup matches the receipt.</summary>
        public static string Restore(string exe)
        {
            exe = Prepare(exe, true);
            string backup = exe + BackupSuffix, receiptPath = exe + ReceiptSuffix;
            Receipt receipt = ReadReceipt(receiptPath);
            if (receipt == null)
                throw new PatchException("Không có biên nhận vá trực tiếp cạnh TS4_x64.exe này, nên công cụ không tự đoán bản gốc. Không file nào bị thay đổi.");
            bool missing = !File.Exists(exe);
            if (!missing)
            {
                byte[] current = ReadExe(exe);
                if (!Patcher.IsPatched(current)) CheckIntact(current);
                if (!Patcher.IsPatched(current))
                    throw new StalePatchException("TS4_x64.exe hiện chưa được vá (có thể game vừa cập nhật hoặc Repair), nên không có gì để khôi phục.");
                if (Patcher.Sha256(current) != receipt.Patched)
                    throw new PatchException("TS4_x64.exe hiện tại không khớp biên nhận (đã bị đổi sau khi vá). Không khôi phục. " + MoveAway);
            }
            if (!File.Exists(backup)) throw new PatchException("Mất file sao lưu " + Path.GetFileName(backup) + ". Không khôi phục.");
            byte[] original = File.ReadAllBytes(backup);
            if (Patcher.Sha256(original) != receipt.Original)
                throw new PatchException("File sao lưu không khớp biên nhận. Không khôi phục.");
            var temps = new List<string>();
            try
            {
                string temp = WriteTemp(exe, original, temps);
                Fail("restore");
                if (BeforeSwap != null) BeforeSwap();
                if (missing ? File.Exists(exe) : !Holds(exe, receipt.Patched))
                    throw new PatchException("TS4_x64.exe vừa bị chương trình khác thay đổi hoặc đang bị khoá. Không khôi phục; hãy đóng launcher rồi thử lại.");
                Swap(temp, exe, temps);
                if (Patcher.Sha256(File.ReadAllBytes(exe)) != receipt.Original)
                    throw new PatchException("Đọc lại TS4_x64.exe sau khi khôi phục không khớp. File sao lưu được giữ lại.");
                File.Delete(backup);
                File.Delete(receiptPath);
            }
            finally { foreach (string temp in temps) if (File.Exists(temp)) File.Delete(temp); }
            return exe;
        }

        /// <summary>One line on the state of this exe, for the player. Only reads, and lets a launcher write or replace the exe meanwhile.</summary>
        public static string Status(string exe)
        {
            string backup = exe + BackupSuffix, copy = Path.Combine(Path.GetDirectoryName(exe), Patcher.OutputName);
            try
            {
                foreach (string path in new[] { exe, backup, exe + ReceiptSuffix }) OwnedFiles.CheckPath(path);
                bool hasReceipt = ReadReceipt(exe + ReceiptSuffix) != null, hasBackup = File.Exists(backup);
                if (!File.Exists(exe))
                    return hasBackup && hasReceipt ? "Mất TS4_x64.exe nhưng còn bản gốc đã lưu: bấm Khôi phục exe gốc." : "Không thấy TS4_x64.exe.";
                byte[] data;
                using (var stream = new FileStream(exe, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))
                using (var memory = new MemoryStream()) { stream.CopyTo(memory); data = memory.ToArray(); }
                if (Patcher.IsPatched(data))
                {
                    Patcher.ValidatePe(data);
                    return "Đã vá: thứ trong game hiện tiếng Việt. " + (hasBackup && hasReceipt ? "Không cần làm gì thêm."
                        : "Không còn bản gốc đã lưu: muốn bỏ bản vá thì dùng Repair của launcher.");
                }
                string patchedSha = Patcher.Sha256(Patcher.Patch(data));
                if (File.Exists(copy))
                    return Holds(copy, patchedSha) ? "File gốc chưa vá. Bản sao đã vá " + Patcher.OutputName + " khớp phiên bản game: mở game bằng bản sao đó thì thứ hiện tiếng Việt."
                        : "Bản sao đã vá " + Patcher.OutputName + " không khớp phiên bản game hiện tại. Bấm Tạo bản sao đã vá để làm lại.";
                if (hasBackup && !hasReceipt && !Holds(backup, Patcher.Sha256(data)))
                    return "Chưa vá. Cạnh game có file " + Path.GetFileName(backup) + " không rõ nguồn: chuyển file đó sang nơi khác rồi bấm Vá trực tiếp.";
                return hasBackup && hasReceipt ? "Chưa vá: game đã cập nhật hoặc Repair sau lần vá trước. Bấm Vá trực tiếp để vá lại."
                    : "Chưa vá: thứ trong game còn tiếng Anh. Bấm Vá trực tiếp để vá.";
            }
            catch (PatchException e) { return "Không vá được: " + e.Message; }
            // Only a hint at the start of the window: whatever goes wrong here must not close it. The buttons report the details.
            catch (Exception) { return "Chưa đọc được file: chương trình khác đang dùng, hoặc thiếu quyền. Đóng launcher rồi mở lại công cụ này."; }
        }

        /// <summary>Deletes only the backup and receipt this tool made, when the exe is no longer patched.</summary>
        public static bool DeleteStale(string exe)
        {
            exe = Prepare(exe);
            string backup = exe + BackupSuffix, receiptPath = exe + ReceiptSuffix;
            Receipt receipt = ReadReceipt(receiptPath);
            if (receipt == null) return false;
            byte[] current = ReadExe(exe);
            if (Patcher.IsPatched(current))
                throw new PatchException("TS4_x64.exe đang là bản vá, file sao lưu còn dùng được. Không xoá.");
            CheckIntact(current);
            if (File.Exists(backup) && Patcher.Sha256(File.ReadAllBytes(backup)) != receipt.Original)
                throw new PatchException("File sao lưu không khớp biên nhận nên không xác minh được là do công cụ tạo. Giữ nguyên.");
            File.Delete(backup);
            File.Delete(receiptPath);
            return true;
        }
    }

    static class Shortcuts
    {
        public const string Name = "The Sims 4 (Thứ tiếng Việt).lnk";

        [ComImport, Guid("00021401-0000-0000-C000-000000000046")]
        class ShellLinkObject { }

        [ComImport, InterfaceType(ComInterfaceType.InterfaceIsIUnknown), Guid("000214F9-0000-0000-C000-000000000046")]
        interface IShellLinkW
        {
            void GetPath([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder file, int max, IntPtr data, uint flags);
            void GetIDList(out IntPtr idList);
            void SetIDList(IntPtr idList);
            void GetDescription([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder value, int max);
            void SetDescription([MarshalAs(UnmanagedType.LPWStr)] string value);
            void GetWorkingDirectory([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder value, int max);
            void SetWorkingDirectory([MarshalAs(UnmanagedType.LPWStr)] string value);
            void GetArguments([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder value, int max);
            void SetArguments([MarshalAs(UnmanagedType.LPWStr)] string value);
            void GetHotkey(out short value);
            void SetHotkey(short value);
            void GetShowCmd(out int value);
            void SetShowCmd(int value);
            void GetIconLocation([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder value, int max, out int index);
            void SetIconLocation([MarshalAs(UnmanagedType.LPWStr)] string value, int index);
            void SetRelativePath([MarshalAs(UnmanagedType.LPWStr)] string value, uint reserved);
            void Resolve(IntPtr window, uint flags);
            void SetPath([MarshalAs(UnmanagedType.LPWStr)] string value);
        }

        // WScript.Shell cannot save the Vietnamese filename on ANSI systems; use the Unicode shell interface.
        static void Read(string path, out string target, out string arguments)
        {
            var link = (IShellLinkW)new ShellLinkObject();
            try
            {
                ((System.Runtime.InteropServices.ComTypes.IPersistFile)link).Load(path, 0);
                var t = new StringBuilder(32768); var a = new StringBuilder(32768);
                link.GetPath(t, t.Capacity, IntPtr.Zero, 0);
                link.GetArguments(a, a.Capacity);
                target = t.ToString(); arguments = a.ToString();
            }
            finally { Marshal.FinalReleaseComObject(link); }
        }

        static IEnumerable<string> Desktops()
        {
            yield return Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);
            yield return Environment.GetFolderPath(Environment.SpecialFolder.CommonDesktopDirectory);
        }

        /// <summary>Arguments of an existing desktop shortcut that starts the original exe, so the copy starts the same way.</summary>
        public static string ArgumentsOf(string originalExe, string desktop)
        {
            foreach (var dir in desktop == Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory) ? Desktops() : new[] { desktop })
            {
                if (string.IsNullOrEmpty(dir) || !Directory.Exists(dir)) continue;
                foreach (var lnk in Directory.GetFiles(dir, "*.lnk"))
                {
                    try
                    {
                        string target, arguments;
                        Read(lnk, out target, out arguments);
                        if (string.Equals(target, originalExe, StringComparison.OrdinalIgnoreCase)) return arguments;
                    }
                    catch (Exception) { }
                }
            }
            return "";
        }

        internal static string Create(string target, string originalExe, string arguments, string desktop)
        {
            string path = Path.Combine(desktop, Name);
            OwnedFiles.CheckPath(path);
            if (File.Exists(path))
            {
                if (OwnedFiles.IsOwned(path, originalExe)) return path;
                throw new PatchException("Lối tắt cùng tên đã tồn tại. Giữ nguyên lối tắt đó; bỏ chọn tạo lối tắt nếu muốn tiếp tục.");
            }
            string temp = Path.Combine(desktop, "VaTenThu-" + Guid.NewGuid().ToString("N") + ".lnk");
            try
            {
                var link = (IShellLinkW)new ShellLinkObject();
                try
                {
                    link.SetPath(target);
                    link.SetArguments(arguments);
                    link.SetWorkingDirectory(Path.GetDirectoryName(target));
                    link.SetIconLocation(originalExe, 0);
                    link.SetDescription("The Sims 4 với tên thứ tiếng Việt");
                    ((System.Runtime.InteropServices.ComTypes.IPersistFile)link).Save(temp, true);
                }
                finally { Marshal.FinalReleaseComObject(link); }
                OwnedFiles.Create(path, originalExe, File.ReadAllBytes(temp));
                return path;
            }
            finally { if (File.Exists(temp)) File.Delete(temp); }
        }

        internal static bool Remove(string originalExe, string desktop)
        {
            return OwnedFiles.Remove(Path.Combine(desktop, Name), originalExe);
        }
    }

    class MainForm : Form
    {
        readonly ComboBox exeBox = new ComboBox { DropDownStyle = ComboBoxStyle.DropDownList, Width = 560 };
        readonly CheckBox shortcutBox = new CheckBox { Text = "Tạo lối tắt \"The Sims 4 (Thứ tiếng Việt)\" trên Desktop", Checked = true, AutoSize = true };
        readonly TextBox log = new TextBox { Multiline = true, ReadOnly = true, ScrollBars = ScrollBars.Vertical, Width = 660, Height = 175 };

        readonly string desktop;

        public MainForm(string preset) : this(preset, Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory)) { }

        internal MainForm(string preset, string shortcutDirectory)
        {
            desktop = shortcutDirectory;
            Text = "Vá tên thứ tiếng Việt - The Sims 4";
            Font = new Font("Segoe UI", 9.5f);
            FormBorderStyle = FormBorderStyle.FixedDialog;
            MaximizeBox = false;
            AutoScaleMode = AutoScaleMode.Dpi;
            ClientSize = new Size(700, 450);

            var intro = new Label
            {
                Text = "Vá trực tiếp: sửa tên thứ ngay trong TS4_x64.exe, có lưu bản gốc để khôi phục (EA App, Origin, ZLOrigin). " +
                       "Tạo bản sao đã vá: chỉ tạo TS4_x64_vi_weekdays.exe cạnh file gốc (bản cài chạy thẳng TS4_x64.exe).",
                Location = new Point(20, 10), Size = new Size(660, 66)
            };
            var pickLabel = new Label { Text = "File TS4_x64.exe của game:", Location = new Point(20, 80), AutoSize = true };
            exeBox.Location = new Point(20, 102);
            var browse = new Button { Text = "Chọn…", Location = new Point(590, 100), Size = new Size(90, 28) };
            var inPlace = new Button { Text = "Vá trực tiếp", Location = new Point(20, 140), Size = new Size(200, 34) };
            var restore = new Button { Text = "Khôi phục exe gốc", Location = new Point(230, 140), Size = new Size(200, 34) };
            shortcutBox.Location = new Point(20, 184);
            var patch = new Button { Text = "Tạo bản sao đã vá", Location = new Point(20, 212), Size = new Size(200, 34) };
            var remove = new Button { Text = "Gỡ bản sao", Location = new Point(230, 212), Size = new Size(120, 34) };
            log.Location = new Point(20, 262);
            Controls.AddRange(new Control[] { intro, pickLabel, exeBox, browse, inPlace, restore, shortcutBox, patch, remove, log });

            browse.Click += delegate { Browse(); };
            inPlace.Click += delegate { Run(DoInPlace); };
            restore.Click += delegate { Run(DoRestore); };
            patch.Click += delegate { Run(DoPatch); };
            remove.Click += delegate { Run(DoRemove); };
            foreach (var dir in GuessGameDirs()) AddCandidates(dir);
            if (!string.IsNullOrEmpty(preset))
            {
                if (Directory.Exists(preset))
                {
                    AddCandidates(preset);
                    string[] candidates = Candidates(preset);
                    if (candidates.Length > 0) Select(candidates[0]);
                }
                else if (File.Exists(preset)) Select(Path.GetFullPath(preset));
            }
            Shown += delegate { ShowStatus(); exeBox.SelectedIndexChanged += delegate { ShowStatus(); }; };
            if (exeBox.Items.Count == 0) Write("Chưa tự tìm thấy game. Bấm \"Chọn…\" và chọn thư mục cài The Sims 4.");
        }

        void Write(string line) { log.AppendText(line + Environment.NewLine); }

        void ShowStatus()
        {
            if (Selected == null) return;
            Write(Selected);
            Refresh();
            Write("    " + InPlace.Status(Selected));
        }

        string Selected { get { return exeBox.SelectedItem as string; } }

        void Select(string exe)
        {
            if (!exeBox.Items.Contains(exe)) exeBox.Items.Add(exe);
            exeBox.SelectedItem = exe;
        }

        static IEnumerable<string> GuessGameDirs()
        {
            foreach (var key in new[] { @"SOFTWARE\Maxis\The Sims 4", @"SOFTWARE\WOW6432Node\Maxis\The Sims 4" })
            {
                string dir = null;
                try { using (var k = Registry.LocalMachine.OpenSubKey(key)) if (k != null) dir = k.GetValue("Install Dir") as string; }
                catch (Exception) { }
                if (!string.IsNullOrEmpty(dir)) yield return dir;
            }
            yield return @"C:\Program Files\EA Games\The Sims 4";
            yield return @"C:\Program Files (x86)\Steam\steamapps\common\The Sims 4";
        }

        internal static string[] Candidates(string dir)
        {
            if (string.IsNullOrEmpty(dir) || !Directory.Exists(dir)) return new string[0];
            return new[] { "TS4_x64.exe", @"Bin\TS4_x64.exe", @"Game\Bin\TS4_x64.exe" }
                .Select(rel => Path.GetFullPath(Path.Combine(dir, rel)))
                .Where(exe => File.Exists(exe) || File.Exists(exe + InPlace.BackupSuffix)).ToArray();
        }

        void AddCandidates(string dir)
        {
            foreach (string exe in Candidates(dir))
                if (!exeBox.Items.Contains(exe)) exeBox.Items.Add(exe);
            if (exeBox.SelectedIndex < 0 && exeBox.Items.Count > 0) exeBox.SelectedIndex = 0;
        }

        void Browse()
        {
            using (var dlg = new FolderBrowserDialog { Description = "Chọn thư mục cài The Sims 4 (thư mục có Game\\Bin, hoặc chính thư mục Bin)",
                SelectedPath = Selected == null ? "" : Path.GetDirectoryName(Selected), ShowNewFolderButton = false })
            {
                if (dlg.ShowDialog(this) != DialogResult.OK) return;
                string[] candidates = Candidates(dlg.SelectedPath);
                AddCandidates(dlg.SelectedPath);
                if (candidates.Length == 0) Write("Không thấy TS4_x64.exe trong thư mục đã chọn: " + dlg.SelectedPath);
                else Select(candidates[0]);
            }
        }

        internal static bool GameRunning()
        {
            foreach (var process in Process.GetProcesses())
            {
                using (process)
                {
                    try
                    {
                        string name = process.ProcessName;
                        if (name.Equals("TS4", StringComparison.OrdinalIgnoreCase) ||
                            name.Equals("TS4_DX9_x64", StringComparison.OrdinalIgnoreCase) ||
                            name.Equals("TS4_x64", StringComparison.OrdinalIgnoreCase) ||
                            name.Equals("TS4_x64_fpb", StringComparison.OrdinalIgnoreCase) ||
                            name.Equals("TS4_x64_vi_weekdays", StringComparison.OrdinalIgnoreCase)) return true;
                    }
                    catch (InvalidOperationException) { }
                }
            }
            return false;
        }

        void Run(Action action)
        {
            if (Selected == null) { Write("Hãy chọn file TS4_x64.exe trước."); return; }
            if (GameRunning())
            {
                Write("The Sims 4 đang chạy. Hãy thoát game rồi thử lại.");
                return;
            }
            try
            {
                UseWaitCursor = true;
                Write("Đang kiểm tra và xử lý...");
                Refresh();
                action();
            }
            catch (PatchException e) { Write("Dừng: " + e.Message); }
            catch (UnauthorizedAccessException e) { Write("Không có quyền ghi (file chỉ đọc hoặc đang bị khoá): " + e.Message);
                Write("Hãy đóng launcher của game. Nếu file đó đang đặt Chỉ đọc (Read-only) trong Properties thì bỏ dấu tích, rồi thử lại."); }
            catch (IOException e) { Write("Lỗi đọc/ghi file: " + e.Message); }
            catch (Exception e) { Write("Không hoàn tất: " + e.Message + ". Các file đã tạo (nếu có) được giữ nguyên để kiểm tra."); }
            finally { UseWaitCursor = false; }
        }

        void DoInPlace()
        {
            string exe = InPlace.PatchInPlace(Selected);
            Write("Đã vá trực tiếp và đọc lại xác minh: " + exe);
            Write("Bản gốc được lưu tại: " + exe + InPlace.BackupSuffix);
            Write("Biên nhận (hash gốc, hash đã vá, phiên bản, giờ UTC): " + exe + InPlace.ReceiptSuffix);
            Write("Giờ mở game như bình thường. Sau mỗi lần game cập nhật hoặc Repair, hãy bấm Vá trực tiếp lại.");
        }

        void DoRestore()
        {
            bool missing = !File.Exists(Selected);
            try
            {
                Write("Đã khôi phục TS4_x64.exe gốc (đã xác minh hash): " + InPlace.Restore(Selected));
                Write("Đã xoá file sao lưu và biên nhận. Muốn vá lại thì bấm Vá trực tiếp.");
                if (missing) Write("Đây là bản lưu lúc vá. Nếu game đã cập nhật sau đó, hãy chạy Repair trong launcher trước khi chơi.");
            }
            catch (StalePatchException e)
            {
                Write(e.Message);
                Write("File sao lưu và biên nhận còn lại là của bản game cũ, không còn dùng được. Bấm Vá trực tiếp để vá bản hiện tại.");
                if (MessageBox.Show(this, "Xoá file sao lưu cũ và biên nhận do công cụ tạo? (TS4_x64.exe hiện tại không bị đụng tới)", Text,
                        MessageBoxButtons.YesNo, MessageBoxIcon.Question) == DialogResult.Yes)
                    Write(InPlace.DeleteStale(Selected) ? "Đã xoá file sao lưu cũ và biên nhận." : "Không có gì để xoá.");
            }
        }

        void DoPatch()
        {
            string exe = Selected;
            string output = Patcher.CreateCopy(exe);
            Write("Bản sao đã được đọc lại và xác minh: " + output);
            Write("File gốc chỉ được mở để đọc, không thay đổi.");
            if (shortcutBox.Checked)
            {
                string args = Shortcuts.ArgumentsOf(exe, desktop);
                Write("Lối tắt: " + Shortcuts.Create(output, exe, args, desktop));
            }
            Write("Đã vá dữ liệu tĩnh. Launcher (EA App, Origin, ZLOrigin) thường mở lại file gốc nên bản sao không có tác dụng; khi đó dùng Vá trực tiếp.");
        }

        void DoRemove()
        {
            string output = Path.Combine(Path.GetDirectoryName(Selected), Patcher.OutputName);
            Write(OwnedFiles.Remove(output, Selected) ? "Đã xoá bản sao đã xác minh: " + output : "Không có bản vá trong thư mục này.");
            try
            {
                Write(Shortcuts.Remove(Selected, desktop) ?
                    "Đã xoá lối tắt có biên nhận khớp." : "Không có lối tắt của công cụ trên Desktop.");
            }
            catch (PatchException e) { Write("Giữ nguyên lối tắt: " + e.Message); }
            Write("Game gốc không bị ảnh hưởng. (Muốn trả lại exe đã vá trực tiếp, dùng Khôi phục exe gốc.)");
        }
    }

    static class Program
    {
        [STAThread]
        static int Main(string[] args)
        {
            // Test mode: VaTenThu.exe --patch <in.exe> <out.exe>  (exit 0 ok, 2 refused, 3 bad usage)
            if (args.Length == 3 && args[0] == "--patch")
            {
                try
                {
                    string expected = Path.Combine(Path.GetDirectoryName(Path.GetFullPath(args[1])), Patcher.OutputName);
                    if (!string.Equals(Path.GetFullPath(args[2]), expected, StringComparison.OrdinalIgnoreCase) || File.Exists(expected)) return 3;
                    Patcher.CreateCopy(args[1]);
                    return 0;
                }
                catch (Exception) { return 2; }
            }
            // Test mode: VaTenThu.exe --patch-inplace <TS4_x64.exe>  or  --restore <TS4_x64.exe>  (exit 0 ok, 2 refused, 3 bad usage)
            if (args.Length > 0 && args[0].StartsWith("--", StringComparison.Ordinal))
            {
                if (args.Length != 2 || (args[0] != "--patch-inplace" && args[0] != "--restore")) return 3;
                try
                {
                    if (args[0] == "--restore") InPlace.Restore(args[1]); else InPlace.PatchInPlace(args[1]);
                    return 0;
                }
                catch (Exception) { return 2; }
            }
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new MainForm(args.Length == 1 ? args[0] : null));
            return 0;
        }
    }
}
