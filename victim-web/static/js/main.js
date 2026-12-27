/**
 * Script điều khiển giao diện Landing Page & Dashboard
 * Thuần JavaScript, không phụ thuộc thư viện ngoài
 */

document.addEventListener("DOMContentLoaded", () => {
    // 1. Điều khiển Hamburger menu trên thiết bị di động
    const mobileMenuBtn = document.getElementById("mobileMenuBtn");
    const navLinks = document.getElementById("navLinks");

    if (mobileMenuBtn && navLinks) {
        mobileMenuBtn.addEventListener("click", () => {
            navLinks.classList.toggle("nav-active");
        });

        // Đóng menu khi click vào một liên kết trong mobile menu
        navLinks.querySelectorAll("a").forEach(link => {
            link.addEventListener("click", () => {
                navLinks.classList.remove("nav-active");
            });
        });
    }

    // 2. Tạo màu ngẫu nhiên hài hòa cho Avatar chữ cái đầu
    const avatarColors = [
        "#1d4ed8", "#0284c7", "#0d9488", "#16a34a", 
        "#d97706", "#dc2626", "#7c3aed", "#db2777"
    ];

    document.querySelectorAll(".avatar-letter").forEach((avatar, index) => {
        const name = avatar.getAttribute("data-name") || "User";
        let hash = 0;
        for (let i = 0; i < name.length; i++) {
            hash = name.charCodeAt(i) + ((hash << 5) - hash);
        }
        const colorIndex = Math.abs(hash) % avatarColors.length;
        avatar.style.backgroundColor = avatarColors[colorIndex];
    });

    // 3. Tự động ẩn các thông báo flash sau 5 giây (nếu có)
    const flashAlerts = document.querySelectorAll(".flash-alert");
    flashAlerts.forEach(alert => {
        setTimeout(() => {
            alert.style.transition = "opacity 0.5s ease-out";
            alert.style.opacity = "0";
            setTimeout(() => alert.remove(), 500);
        }, 5000);
    });
});
