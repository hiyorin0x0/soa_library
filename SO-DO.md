# Sơ đồ nghiệp vụ và dữ liệu

## Phân rã chức năng

```mermaid
flowchart TD
    A[Quản lý thư viện] --> B[Books]
    A --> C[Members]
    A --> D[Loans]
    A --> E[Reports]
    B --> F[Chủ đề sách và kho]
    C --> G[Thẻ và xác minh]
    C --> H[Kiểm tra nghĩa vụ ra trường]
    D --> I[Đặt chỗ và giao sách]
    D --> J[Gia hạn, trả và báo mất]
    D --> K[Phạt và thu tiền]
    E --> L[Quá hạn và thống kê]
```

## Luồng dữ liệu

```mermaid
flowchart LR
    R[Độc giả] -->|Tra cứu và đặt| G[Gateway]
    S[Thủ thư] -->|Thẻ, phiếu, sao kê đã kiểm tra| G
    G -->|HTTP và JWT| M[Members]
    G -->|HTTP và JWT| B[Books]
    G -->|HTTP và JWT| L[Loans]
    G -->|HTTP và JWT| P[Reports]
    M <-->|Thẻ và xác minh| D[(SQLite dùng chung)]
    B <-->|Đầu sách và số bản| D
    L <-->|Phiếu, số bản, hàng chờ và biên nhận| D
    D -->|Dữ liệu lưu thông| P
    D -->|Nghĩa vụ chưa xử lý| N[Tác vụ nhắc nợ]
    N -->|Ghi mốc đã gửi| D
    N -->|Email nhắc| R
    N -->|Email phối hợp| U[Nhà trường]
    U -->|Thông tin nghỉ học| S
```

## Mô hình thực thể liên kết

```mermaid
erDiagram
    CATEGORIES o|--o{ BOOKS : category_id
    MEMBERS ||--o| READER_VERIFICATIONS : member_id
    USERS o|--o{ READER_VERIFICATIONS : staff_id
    MEMBERS ||--o{ LOANS : member_id
    BOOKS ||--o{ LOANS : book_id
    USERS o|--o{ LOANS : librarian_id
    MEMBERS ||--o{ RESERVATIONS : member_id
    BOOKS ||--o{ RESERVATIONS : book_id
    RESERVATIONS o|--o| LOANS : fulfilled_loan_id
    LOANS ||--o| FINE_RECEIPTS : loan_id
    USERS ||--o{ FINE_RECEIPTS : staff_id
    LOANS ||--o{ COLLECTION_NOTICES : loan_id
```
