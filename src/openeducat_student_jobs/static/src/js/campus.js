/* Antigravity Staggered Entrance Animations */
(function () {
    "use strict";
    document.addEventListener("DOMContentLoaded", function () {
        if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
            return;
        }
        var cards = document.querySelectorAll(".enpo-stagger");
        if (!cards.length) {
            return;
        }
        if (window.gsap) {
            window.gsap.from(cards, {
                y: 22,
                opacity: 0,
                duration: 0.55,
                stagger: 0.08,
                ease: "power3.out",
                clearProps: "transform"
            });
        }
    });
})();
