"""
CỜ TƯỚNG THỰC TẾ - HƯỚNG DẪN HOÀN CHỈNH

Dự án này triển khai cờ tướng (Chinese Chess) với hệ thống AI thông minh.

═══════════════════════════════════════════════════════════════════════════════
1. CẤU TRÚC DỰ ÁN
═══════════════════════════════════════════════════════════════════════════════

src/
├── main_cờ_tướng.py              # Chương trình chính với menu
├── test_ai_vs_ai.py              # Test AI đấu AI
├── test_nước_hợp_lệ.py           # Test sinh nước
│
└── tictactoe/
    ├── game/
    │   ├── __init__.py
    │   └── caro_thực_tế.py        # Luật chơi cờ tướng
    │
    ├── ai/
    │   ├── __init__.py
    │   ├── rollout.py              # Random rollout
    │   └── caro_agents_thực_tế.py  # Minimax + MCTS agents
    │
    └── ui/
        ├── __init__.py
        └── giao_diện_cờ_tướng.py   # Hiển thị console

═══════════════════════════════════════════════════════════════════════════════
2. LUẬT CHƠI CỜ TƯỚNG
═══════════════════════════════════════════════════════════════════════════════

Bàn cờ: 10 hàng × 9 cột
Vị trí ban đầu:
  - ĐỎ: hàng 0-3 (phía dưới)
  - ĐEN: hàng 6-9 (phía trên)
  - Sông: hàng 3-5 (giữa)
  - Cung: cột 3-5 (giữa)

Các quân cờ (tổng 32 quân mỗi bên):
  1. VUA (V): Di chuyển 1 ô trong cung
  2. TƯỚNG (T): Di chuyển 1 ô trong cung (gặp VUA thì thua)
  3. TỆ (t): Di chuyển theo đường chéo 1 ô trong cung
  4. MÃ (M): Di chuyển hình chữ L (2-1 hoặc 1-2)
  5. XE (X): Di chuyển thẳng (hàng, cột) không được qua quân
  6. PHÁO (P): Di chuyển thẳng, bắt qua quân
  7. BINH (B): Di chuyển 1 ô, sau sông di chuyển thêm ngang

Điều kiện thắng:
  - Bắt được VUA của đối thủ

═══════════════════════════════════════════════════════════════════════════════
3. HỆ THỐNG AI
═══════════════════════════════════════════════════════════════════════════════

A. MINIMAX + ALPHA-BETA PRUNING (AgentMinimax_CờTướng)
   - Tìm kiếm sâu với cắt tỉa Alpha-Beta
   - Độ sâu configurable
   - Nhanh với bàn cờ có ít nước
   - Chậm với bàn lớn (40+ nước)

   Cách dùng:
     agent = AgentMinimax_CờTướng(độ_sâu=2)
     kết_quả = agent.chọn_nước(trạng_thái, rng)

B. MCTS + UCT (AgentMCTS_CờTướng)
   - Monte Carlo Tree Search với Upper Confidence bound applied to Trees
   - Sinh ra cây tìm kiếm iteratively
   - Mỗi nút: so sánh theo UCB = giá_trị_trung_bình + khám_phá * sqrt(ln(cha) / con)
   - Lần lặp configurable (5-100)

   Cách dùng:
     agent = AgentMCTS_CờTướng(lần_lặp=20)
     kết_quả = agent.chọn_nước(trạng_thái, rng)

═══════════════════════════════════════════════════════════════════════════════
4. CHẠY CHƯƠNG TRÌNH
═══════════════════════════════════════════════════════════════════════════════

A. MENU CHÍNH (tương tác)
   
   $> python src/main_cờ_tướng.py
   
   Menu:
   1. Chơi với AI (3 độ khó)
   2. Chơi tay đôi (người vs người)
   3. Xem AI đấu AI (MCTS vs Minimax)
   4. Thoát

   Nhập tọa độ: "hàng cột" (ví dụ: "1 4" để di chuyển vua ĐỎ)
   
   LƯỚI CHỈ DẪN:
   
        0  1  2  3  4  5  6  7  8 
    0   o  o  .  o  .  o  .  o  o   <- Hàng 0 (ĐỎ)
    1   .  .  .  .  o  .  .  .  .
    2   .  o  .  o  .  o  .  o  .
    3   o  .  o  .  o  .  o  .  o   <- Binh (ĐỎ)
    4   .  .  .  .  .  .  .  .  .
    5   .  .  .  .  .  .  .  .  .   <- Sông (giữa)
    6   x  .  x  .  x  .  x  .  x   <- Binh (ĐEN)
    7   .  x  .  x  .  x  .  x  .
    8   .  .  .  .  x  .  .  .  .
    9   x  x  .  x  .  x  .  x  x   <- Hàng 9 (ĐEN)
   
   Ký hiệu:
     o = ĐỎ
     x = ĐEN
     . = Trống

B. TEST AI VS AI

   $> python src/test_ai_vs_ai.py
   
   - Chơi 5 nước demo
   - Hiển thị từng bàn cờ
   - Hiển thị nước được chọn và giá trị

C. TEST SINH NƯỚC HỢP LỆ

   $> python src/test_nước_hợp_lệ.py
   
   - Kiểm tra sinh nước chính xác
   - Hiển thị 10 nước đầu tiên

═══════════════════════════════════════════════════════════════════════════════
5. LỚPSTRUCT CHÍNH
═══════════════════════════════════════════════════════════════════════════════

A. TrạngThái_CờTướng
   
   Thuộc tính:
   - bàn: dict {(hàng, cột): Quân}
   - bên_đi: Bên.ĐỎ hoặc Bên.ĐEN
   - lịch_sử_nước: List[Nước]
   - SỐ_HÀNG = 10
   - SỐ_CỘT = 9

   Phương thức:
   - _lấy_nước_hợp_lệ() -> List[Nước]
   - đi_nước(nước: Nước) -> TrạngThái_CờTướng (mới)
   - kết_thúc() -> bool
   - lấy_người_thắng() -> Bên
   - đánh_giá() -> float (0-1)

B. Nước
   
   Thuộc tính:
   - từ_vị_trí: Tuple[int, int]  (hàng, cột)
   - đến_vị_trí: Tuple[int, int] (hàng, cột)

C. KếtQuả_Tìm_Kiếm
   
   Thuộc tính:
   - nước: Nước
   - giá_trị: float
   - lần_lặp: int (cho MCTS)
   - nút: int (số nút đánh giá)

═══════════════════════════════════════════════════════════════════════════════
6. VÍ DỤ MÃ
═══════════════════════════════════════════════════════════════════════════════

A. Lấy nước hợp lệ
   
   from tictactoe.game.caro_thực_tế import TrạngThái_CờTướng
   
   trạng_thái = TrạngThái_CờTướng()
   nước_hợp_lệ = trạng_thái._lấy_nước_hợp_lệ()
   print(f"Có {len(nước_hợp_lệ)} nước")

B. Đi nước
   
   nước = nước_hợp_lệ[0]
   trạng_thái_mới = trạng_thái.đi_nước(nước)
   print(f"Bên đi tiếp: {trạng_thái_mới.bên_đi}")

C. Dùng AI - Minimax
   
   from tictactoe.ai.caro_agents_thực_tế import AgentMinimax_CờTướng
   from random import Random
   
   agent = AgentMinimax_CờTướng(độ_sâu=2)
   rng = Random()
   
   kết_quả = agent.chọn_nước(trạng_thái, rng)
   print(f"AI chọn: {kết_quả.nước}")
   print(f"Giá trị: {kết_quả.giá_trị:.2f}")

D. Dùng AI - MCTS
   
   from tictactoe.ai.caro_agents_thực_tế import AgentMCTS_CờTướng
   
   agent = AgentMCTS_CờTướng(lần_lặp=50)
   kết_quả = agent.chọn_nước(trạng_thái, rng)
   print(f"AI chọn: {kết_quả.nước}")
   print(f"Lần lặp: {kết_quả.lần_lặp}")

═══════════════════════════════════════════════════════════════════════════════
7. PERFORMANCE & TUNING
═══════════════════════════════════════════════════════════════════════════════

Minimax:
  - Độ sâu 1: ~39 nước, tương đối nhanh (~1s)
  - Độ sâu 2: ~39*39 = 1500 nút, chậm (~30s)
  - Độ sâu 3+: Rất chậm (~5min+)
  
  Khuyến nghị: Dùng độ sâu ≤ 2

MCTS:
  - 5 lần lặp: Nhanh, chất lượng thấp
  - 20 lần lặp: Cân bằng (~2s)
  - 50+ lần lặp: Chậm nhưng tốt (~10s)
  
  Khuyến nghị: Dùng 20-50 lần lặp

═══════════════════════════════════════════════════════════════════════════════
8. ENVIRONMENT
═══════════════════════════════════════════════════════════════════════════════

Python: 3.9+
Encoding: UTF-8 (do có tiếng Việt)

Chạy với UTF-8:
  
  $> set PYTHONIOENCODING=utf-8
  $> python src/main_cờ_tướng.py

Hoặc (Linux/Mac):
  
  $> PYTHONIOENCODING=utf-8 python src/main_cờ_tướng.py

═══════════════════════════════════════════════════════════════════════════════
9. LƯỚI LẤY TỌA ĐỘ
═══════════════════════════════════════════════════════════════════════════════

   CỘT:  0  1  2  3  4  5  6  7  8
        
HÀNG 0  |V ||Vn||  |T  |  |T  |  |Vn||V |   <- Vua, Tướng ĐỎ
HÀNG 1  |  ||  ||  |  |V  |  |  |  |  |   <- Vua ĐỎ
HÀNG 2  |  ||Vn||  |T  |  |T  |  |Vn||  |   <- Tệ ĐỎ
HÀNG 3  |B ||  ||B  |  |B  |  |B  |  |B |   <- Binh ĐỎ
HÀNG 4  |  ||  ||  |  |  |  |  |  |  |   <- Sông
HÀNG 5  |  ||  ||  |  |  |  |  |  |  |   <- Sông
HÀNG 6  |B ||  ||B  |  |B  |  |B  |  |B |   <- Binh ĐEN
HÀNG 7  |  ||Vn||  |T  |  |T  |  |Vn||  |   <- Tệ ĐEN
HÀNG 8  |  ||  ||  |  |V  |  |  |  |  |   <- Vua ĐEN
HÀNG 9  |V ||Vn||  |T  |  |T  |  |Vn||V |   <- Vua, Tướng ĐEN

═══════════════════════════════════════════════════════════════════════════════
10. TRẠNG THÁI NGÔN NGỮ
═══════════════════════════════════════════════════════════════════════════════

✅ HOÀN THÀNH:
   ✓ Luật chơi cơ bản
   ✓ Sinh nước hợp lệ
   ✓ Minimax + Alpha-Beta
   ✓ MCTS + UCT
   ✓ Giao diện console
   ✓ Menu tương tác (3 chế độ)
   ✓ Test & demo

❌ CHƯA CÓ:
   ✗ Giao diện GUI
   ✗ Save/Load game
   ✗ Opening book
   ✗ Endgame solver
   ✗ Network multiplayer

═══════════════════════════════════════════════════════════════════════════════

"""

if __name__ == "__main__":
    print(__doc__)
