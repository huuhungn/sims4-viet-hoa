# Việt hoá The Sims 4

![Ngôi nhà ban đêm dựng từ các dấu tiếng Việt, Thỏ Hoa bên cửa sổ tròn và U Linh Bóng Đêm ngoài hiên, với dòng chữ Chơi bằng tiếng Việt](docs/images/banner.png)

Bản dịch tiếng Việt miễn phí cho The Sims 4, do người hâm mộ làm. Dịch chữ của bản gốc và các gói mở rộng, kèm phông chữ
đủ dấu tiếng Việt.

**[Tải bản mới nhất](https://github.com/huuhungn/sims4-viet-hoa/releases/latest)**: chọn file `SimsVietHoa-<ngày>.zip` ở mục
Assets.

**Bản mới nhất** đã kiểm tra với game **1.130.87** trên Windows, dịch bản gốc và mọi gói mở rộng (khoảng 167.000 dòng chữ). Game mới hơn vẫn
dùng được, chữ mới thêm hiện tiếng Anh.

*A free, fan-made Vietnamese translation of The Sims 4. Build and source notes in English: [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md).*

![Menu tương tác, bảng sự nghiệp và tâm trạng bằng tiếng Việt trong game](docs/images/interactions.jpg)

| Lịch | Chọn sự nghiệp | Học bổng |
|---|---|---|
| ![Lịch hộ gia đình với các lễ hội](docs/images/calendar.jpg) | ![Bảng chọn sự nghiệp](docs/images/careers.jpg) | ![Bảng giới thiệu học bổng đại học](docs/images/scholarships.jpg) |

*Ảnh chụp trong game. Tên thứ trong ảnh (Thứ Hai, T4) là phần tùy chọn, cần thêm công cụ
[VaTenThu](#tên-thứ-trong-lịch-và-đồng-hồ-vatenthu-chỉ-windows).*

- [Cài đặt](#cài-đặt)
- [Cập nhật lên bản mới](#cập-nhật-lên-bản-mới)
- [Phần tùy chọn](#phần-tùy-chọn)
- [Gỡ bỏ](#gỡ-bỏ)
- [Lỗi thường gặp](#lỗi-thường-gặp)
- [Báo câu dịch sai](#báo-câu-dịch-sai)
- [Kiểm tra file tải về](#kiểm-tra-file-tải-về-verifying-downloads)
- [Ghi công và giấy phép](#ghi-công-và-giấy-phép)

## Cài đặt

Cách cài trên Windows và Mac giống nhau, chỉ khác chỗ mở thư mục. Bản dịch được kiểm tra trong game trên Windows; bản Mac dùng
cùng loại file mod nhưng **chưa được kiểm tra**. Nếu bạn chơi trên Mac, hãy [báo kết quả](https://github.com/huuhungn/sims4-viet-hoa/issues/new/choose) giúp.

1. **Để ngôn ngữ game là English** (đổi trong launcher bạn dùng để mở game). Bản dịch thay chữ tiếng Anh, nên game đang để
   ngôn ngữ khác sẽ không đổi gì.
2. **Bật mod.** Mở game, vào *Game Options > Other*, tích *Enable Custom Content and Mods*, bấm *Apply Changes* rồi thoát game.
   Lúc này chữ trong game còn là tiếng Anh, vị trí các mục giống ảnh dưới (chụp khi đã cài bản dịch).

   ![Mục Khác trong Tùy Chọn Game, với Bật Nội Dung Tùy Chỉnh Và Mod và Cho Phép Script Mod đã tích](docs/images/game-options.jpg)

3. **Giải nén** file zip vừa tải. Đừng chép thẳng file zip vào thư mục Mods.
4. **Mở thư mục Mods của game:**
   - Windows: `Documents\Electronic Arts\The Sims 4\Mods`. Nếu máy dùng OneDrive, thư mục Documents có thể nằm trong
     `OneDrive\Documents`.
   - Mac: mở Finder, vào `Documents/Electronic Arts/The Sims 4/Mods`.
5. **Chép cả hai file** trong thư mục `Mods` của gói tải về vào đó. Nếu đang có bản Việt hoá hoặc phông tiếng Việt khác, hãy
   xoá chúng khỏi thư mục Mods của game trước.
   - `SimsVietHoa.package`: toàn bộ chữ đã dịch.
   - `SimsVietHoa_Font.package`: phông chữ tiếng Việt. Thiếu file này, chữ có dấu sẽ hiện thành ô vuông.
6. **Mở game.** Chữ trong game hiện tiếng Việt.

Hướng dẫn này cũng có trong file `HUONG-DAN.txt` của gói tải về.

## Cập nhật lên bản mới

1. Thoát game.
2. Chép hai file mới vào thư mục Mods, chọn ghi đè nếu máy hỏi. Tên file luôn giữ nguyên.
3. Nếu bạn từng cài bản 23/12/2026 trở về trước: xoá file `SimsVietHoa_<ngày>.package` cũ (tên có ngày) trong thư mục Mods. Chỉ
   phải làm một lần này, nếu không thì hai bản dịch sẽ nằm cạnh nhau.
4. Nếu đang dùng mod SaveText: chép cả thư mục `TuyChon/SimsVietHoa_SaveText` mới vào thư mục Mods, chọn ghi đè. Đừng chép riêng file
   `.ts4script` ra ngoài thư mục đó, nếu không thì bản cũ vẫn còn. File cũ không biết câu dịch mới.

**Khi game cập nhật:** game tự tắt mod sau mỗi lần cập nhật. Hãy bật lại như bước 2 phần Cài đặt (thêm *Script Mods Allowed* nếu dùng SaveText)
**trước khi lưu game**, vì lưu lúc mod đang tắt có thể làm mất đồ tùy chỉnh khác trong save
([giải thích của EA](https://help.ea.com/en/help/the-sims/the-sims-4/mods-and-the-sims-4-game-updates/)). Bản dịch vẫn dùng được; chữ mới của bản
cập nhật hiện tiếng Anh cho tới bản Việt hoá sau.

## Phần tùy chọn

### Mô tả có sẵn trong save cũ (SaveText)

Khi tạo save, game chép mô tả có sẵn của hộ gia đình, lô đất, thế giới và Triều Đại thẳng vào save, nên file dịch không đổi được
chúng. Mod SaveText đổi các mô tả đó sang tiếng Việt, cùng với tên các lô đất và hộ gia đình có sẵn. Mô tả bạn tự viết và tên bạn tự
đặt được giữ nguyên.

1. **Sao lưu save trước:** chép thư mục `Electronic Arts/The Sims 4/saves` ra chỗ khác. Khi bạn lưu game, bản dịch được ghi
   vào save, và gỡ mod không trả lại tiếng Anh.
2. Chép cả thư mục `TuyChon/SimsVietHoa_SaveText` của gói tải về vào thư mục Mods.
3. Trong *Game Options > Other*, tích thêm *Script Mods Allowed* rồi khởi động lại game.
4. Vào chơi một lô đất. Muốn chạy lại, bấm Ctrl+Shift+C (Mac: Cmd+Shift+C), gõ `vi.savetext` rồi Enter.

### Tên thứ trong lịch và đồng hồ (VaTenThu, chỉ Windows)

Tên thứ (Monday, Thur.) nằm trong file chạy của game nên mod không đổi được. Công cụ `VaTenThu-<ngày>.zip` ở cùng trang tải
sẽ vá file `TS4_x64.exe` trên máy bạn, có sao lưu và nút khôi phục. Hướng dẫn nằm trong file `HUONG-DAN.txt` của gói đó. Bạn cần vá lại
sau mỗi lần game cập nhật hoặc Repair. Không dùng công cụ này thì game vẫn chạy bình thường.

## Gỡ bỏ

Thoát game, xoá `SimsVietHoa.package` (bản cũ có thêm ngày trong tên), `SimsVietHoa_Font.package` và thư mục `SimsVietHoa_SaveText` (nếu có) khỏi thư
mục Mods. Nếu đã vá tên thứ, mở `VaTenThu.exe`, chọn đúng bản cài game rồi bấm *Khôi phục exe gốc* (nếu đã tạo bản sao
đã vá thì bấm *Gỡ bản sao*).

## Lỗi thường gặp

**Cách nhanh nhất trên Windows:** tải `KiemTra-<ngày>.zip` ở [trang tải về](https://github.com/huuhungn/sims4-viet-hoa/releases/latest),
giải nén rồi mở `KiemTra.cmd`. Công cụ xem mod đã bật chưa, đủ file chưa, có đúng bản mới không, rồi chỉ chỗ cần sửa. Nó chỉ đọc,
không thay đổi gì trên máy. Nếu Windows cảnh báo, bấm *More info* rồi *Run anyway*; mã nguồn nằm trong
[`tools/KiemTra`](tools/KiemTra).

Hoặc tự xem từng lỗi dưới đây.

**Game vẫn toàn tiếng Anh.** Kiểm tra lần lượt:

- *Enable Custom Content and Mods* đã bật chưa? Game tắt mục này sau mỗi lần cập nhật.
- Sau khi bật, bạn đã thoát hẳn và mở lại game chưa?
- File `.package` đã giải nén và nằm đúng thư mục Mods mà game đang dùng chưa? Trên Windows có OneDrive, hãy kiểm tra cả hai thư mục Documents.

**Game hiện ngôn ngữ khác, không phải tiếng Anh hay tiếng Việt.** Đổi ngôn ngữ game về English trong launcher. Một số bản game bị khoá theo vùng và không có tiếng Anh; bản dịch này không dùng được với
các bản đó.

**Chữ có dấu hiện thành ô vuông.** Thiếu `SimsVietHoa_Font.package`, hoặc một phông khác trong thư mục Mods đang đè lên. Chép lại file
phông và xoá phông tiếng Việt khác.

**Lúc hiện câu cũ, lúc hiện câu mới sau khi cập nhật.** Trong thư mục Mods còn file cũ có ngày trong tên, dạng `SimsVietHoa_<ngày>.package`. Xoá
file đó, chỉ giữ `SimsVietHoa.package`.

**Một vài câu vẫn là tiếng Anh.** Thường là chữ mới của bản cập nhật game, mô tả nằm sẵn trong save (xem [SaveText](#mô-tả-có-sẵn-trong-save-cũ-savetext)), hoặc chữ
của mod khác. Nếu không phải các trường hợp này, hãy [báo lại](#báo-câu-dịch-sai).

**Tên Sim bằng chữ Trung, Nhật, Hàn không hiện.** Gói phông chỉ có vài chữ Trung, Nhật, Hàn mà bản dịch dùng. Đây là giới hạn
đã biết.

**SaveText không chạy.** Kiểm tra *Script Mods Allowed* đã bật, và file `.ts4script` nằm trong `Mods/SimsVietHoa_SaveText`, không sâu hơn một thư mục.

**Windows cảnh báo khi mở `VaTenThu.exe`.** Công cụ không mua chứng thư ký số nên Windows có thể báo "Unknown publisher". Hãy
[kiểm tra nguồn gốc file](#kiểm-tra-file-tải-về-verifying-downloads) trước. Nếu file đúng mà Windows vẫn chặn, bấm *More info* rồi *Run anyway*.

**Mất file `TS4_x64.exe` sau khi vá tên thứ.** Có thể phần mềm diệt virus đã cách ly file. Tải `VaTenThu.exe` bản mới nhất, mở lên rồi bấm
*Khôi phục exe gốc* (nếu đã tạo bản sao lưu). Nếu game đã cập nhật sau khi vá, hãy dùng *Repair* trong launcher.

## Báo câu dịch sai

- **Không cần tài khoản:** [điền phiếu báo lỗi trên web](https://sims4-viet-hoa-bao-loi.huuhungn.workers.dev). Phiếu chỉ nhận chữ, không nhận ảnh, và không có chỗ trả lời lại bạn.
- **Có tài khoản GitHub:** [mở phiếu trên GitHub](https://github.com/huuhungn/sims4-viet-hoa/issues/new/choose) và chọn loại phiếu. Phiếu này gửi được ảnh chụp
  màn hình và bạn sẽ thấy câu trả lời.

Câu tiếng Việt bạn thấy là đủ để tìm ra câu đó; có thêm câu tiếng Anh gốc thì sửa nhanh hơn.

Muốn biết một thuật ngữ được dịch thống nhất ra sao, xem [bảng thuật ngữ](docs/THUAT-NGU.md).

## Kiểm tra file tải về (verifying downloads)

Chỉ tải từ [trang phát hành của repo này](https://github.com/huuhungn/sims4-viet-hoa/releases). Gói chính chỉ có file mod và file chữ, không có chương trình nào để chạy.

Mỗi bản phát hành có file `SHA256SUMS.txt` ghi mã SHA-256 của các file zip. Tính mã của file bạn tải rồi so với mã trong đó, không phân biệt chữ hoa,
chữ thường. Ví dụ với file `SimsVietHoa-20261229-5.zip` nằm trong thư mục Downloads:

- Windows (PowerShell): `Get-FileHash ~\Downloads\SimsVietHoa-20261229-5.zip`
- Mac (Terminal): `shasum -a 256 ~/Downloads/SimsVietHoa-20261229-5.zip`

`VaTenThu` được GitHub build từ mã nguồn trong repo này và có chứng thực nguồn gốc. Nếu có GitHub CLI, kiểm tra bằng
`gh attestation verify VaTenThu.exe --repo huuhungn/sims4-viet-hoa`.

## Ghi công và giấy phép

- Dự án do [huuhungn](https://github.com/huuhungn) thực hiện và duy trì. Bản dịch được làm và kiểm tra bằng [sims4-translation-hub](https://github.com/huuhungn/sims4-translation-hub).
- Phông chữ dựng từ [Public Sans](https://github.com/uswds/public-sans), [Noto Sans](https://github.com/notofonts/latin-greek-cyrillic) và
  [Noto Sans CJK](https://github.com/notofonts/noto-cjk), giấy phép SIL OFL 1.1. Chi tiết, gồm cả phần giữ nguyên của EA: [FONT-LICENSES.txt](tools/SimsVietHoa_Font/FONT-LICENSES.txt).
- Mã nguồn các công cụ theo [giấy phép MIT](LICENSE).

Dự án không liên quan tới Electronic Arts và không được Electronic Arts xác nhận. The Sims 4 là nhãn hiệu của Electronic Arts.

This project is not endorsed by or affiliated with EA or its licensors.
