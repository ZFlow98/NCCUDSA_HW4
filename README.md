# 資料結構作業四：In-Place Quick-Sort with Duplicate Keys

截止日期：2027/1/3（日）23:59（臺灣時間，UTC+8）

學號：114703059　姓名：李秉澄
執行環境：Windows 11 (x86_64), g++ (MinGW-W64 x86_64-ucrt-posix-seh) 14.2.0 (-std=c++20), python 3.10.11

GNU/Linux (Arch Linux, x86_64, Linux 6.18.65-1-lts), g++ (GCC 16.2.1, -std=c++20), Python 3.14.10

## 一、分工

- 依作業說明完成 quicksort.hpp 中的 TODO 1（partition3）與 TODO 2（inPlaceQuickSort），符合行為及效率規格即可選擇自己的實作方式。
- 除 spec 允許新增的標準庫 include 外，只修改指定的 BEGIN/END TODO 或 PRIVATE HELPERS 區塊。保留標記及其餘內容。
- entry.hpp、test_support.hpp、partition_audit.hpp、public_tests.cpp、run_public_tests.py、submission_check.py、hw4_fixed_template.hpp、driver.cpp 及 examples/ 由教師提供。不需自行產生測資。尚未完成的 TODO 會丟出 std::logic_error，公開測試失敗是預期行為。
- 本檔只需填寫學號、姓名、執行環境，另填 ai_disclosure.md。ˋXˇ

## 二、公開測試

正式批改環境為 Linux、g++ 13.3、`-std=c++20`。本機可使用其他編譯器，但程式須相容於正式環境。ˋ

在解壓縮後的 HW4_starter 目錄中執行（需要 g++、Python 3）：

~~~bash
python3 run_public_tests.py
~~~

此指令先檢查標記、用教師固定 template 重組 header 並檢查編譯結果，再執行五組公開測試。打包後請檢查實際要上傳的 ZIP：

~~~bash
python3 run_public_tests.py --check-submission studentID_HW4.zip
~~~

省略 ZIP 檔名時，`--check-submission` 檢查目前的 quicksort.hpp，不執行功能測試。**繳交前請確認 `Submission format OK`；若本機支援完整檢查，還應確認 `Compiled implementation checks OK`。** 若有 FAILED 或 REVIEW WARNING，請檢查第四節：partition3 不可另建陣列／vector 複製整個範圍，也不可先排序再找 equal region。WARNING 只供檢查，不直接扣分。編譯檢查需 GNU nm（binutils）；本機 incomplete 時可利用 WSL、Ubuntu 24.04 Docker（需安裝 g++ 與 binutils）或可用的 Linux 工作站，不需 TA 的環境，incomplete 本身不扣分。公開測試即使通過，也不代表符合實作限制。檢查工具及固定 template 不需繳交。


全部通過時顯示 `5/5 public cases passed.`。每組獨立執行，單組崩潰或逾時不影響其他組。也可不使用 Python，直接編譯及指定測試：

~~~bash
g++ -std=c++20 -O2 -Wall -Wextra -pedantic public_tests.cpp -o public_tests
./public_tests list
./public_tests partition_mixed
./public_tests sort_ranges
~~~

`list` 列出公開測試名稱。每組顯示 PASS 或 FAIL。Windows 可依環境使用 `python`、`public_tests.exe`。如使用 clang++，可設定 CXX=clang++ 或替換編譯指令。

Linux 上如要協助定位 index 越界或其他記憶體錯誤，可使用 sanitizer：

~~~bash
g++ -std=c++20 -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer public_tests.cpp -o public_tests_debug
./public_tests_debug partition_range
~~~

請以 UTF-8 存檔，避免整份 header 自動排版；可依 spec 新增 C++20 標準庫 include，提交前移除除錯輸出。

## 三、觀察 partition 與 sorting 結果

~~~bash
g++ -std=c++20 -O2 -Wall -Wextra -pedantic driver.cpp -o driver
./driver < examples/01_partition.in
./driver < examples/02_sort_range.in
./driver < examples/03_all_equal.in
~~~

Driver 的第一行格式為 `PARTITION n a b` 或 `SORT n a b`。接續 n 組 key、value，a/b 為指定的 inclusive endpoints。每次執行處理一個操作。

| 操作 | 輸出 |
|---|---|
| PARTITION | EQUAL_RANGE lo hi；ARRAY（partition 後完整 array） |
| SORT | ARRAY（排序後完整 array） |

Array 中每筆 entry 以 key:value 顯示。examples/ 內附參考 `.out`；只代表一種合法結果，區域內及相同 key 的順序可能與範例不同。評分依正式 API 與行為測試，而非比對 driver 輸出。

## 四、繳交

依作業說明將 quicksort.hpp、README.md、ai_disclosure.md 三個檔案放入 studentID_HW4.zip。其他教師支援檔、執行檔與 examples 不需繳交。批改使用教師原版固定區塊與你的 TODO／helper 內容。
