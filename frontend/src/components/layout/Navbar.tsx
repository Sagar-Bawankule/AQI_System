"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState, useEffect } from "react";
import { useTheme } from "@/components/providers/ThemeProvider";

const navLinks = [
    { href: "/", label: "Dashboard" },
    { href: "/trends", label: "Trends" },
    { href: "/forecast", label: "Forecast" },
    { href: "/health", label: "Health" },
    { href: "/map", label: "Map" },
];

function AuthButtons() {
    const [isAuthenticated, setIsAuthenticated] = useState(false);
    const [user, setUser] = useState<any>(null);
    const router = useRouter();

    useEffect(() => {
        // Check authentication status on mount and when local storage changes
        const checkAuth = () => {
            const token = localStorage.getItem("token");
            const userData = localStorage.getItem("user");
            if (token && userData) {
                setIsAuthenticated(true);
                setUser(JSON.parse(userData));
            } else {
                setIsAuthenticated(false);
                setUser(null);
            }
        };

        checkAuth();
        window.addEventListener('storage', checkAuth);
        // Custom event for immediate updates within the same window
        window.addEventListener('auth-change', checkAuth);

        return () => {
            window.removeEventListener('storage', checkAuth);
            window.removeEventListener('auth-change', checkAuth);
        };
    }, []);

    const handleLogout = () => {
        localStorage.removeItem("token");
        localStorage.removeItem("user");
        // Dispatch event so other components know
        window.dispatchEvent(new Event('auth-change'));
        window.dispatchEvent(new Event('storage'));
        setIsAuthenticated(false);
        setUser(null);
        router.push("/");
    };

    if (!isAuthenticated) {
        return (
            <>
                <Link href="/login">
                    <button className="px-4 py-2 rounded-lg text-sm font-medium text-foreground hover:bg-muted transition-colors">
                        Login
                    </button>
                </Link>
                <Link href="/register">
                    <button className="px-4 py-2 rounded-lg text-sm font-medium bg-primary text-primary-foreground hover:opacity-90 transition-opacity">
                        Register
                    </button>
                </Link>
            </>
        );
    }

    return (
        <div className="flex items-center gap-3">
            <div className="text-sm font-medium hidden lg:block">
                Hello, {user?.username}
            </div>
            <Link href="/profile">
                <button className="px-3 py-1.5 rounded-lg text-xs font-medium bg-primary/10 text-primary hover:bg-primary/20 transition-colors">
                    Profile
                </button>
            </Link>
            {user?.role === 'admin' && (
                <Link href="/admin">
                    <button className="px-3 py-1.5 rounded-lg text-xs font-medium bg-muted text-muted-foreground hover:text-foreground transition-colors">
                        Admin
                    </button>
                </Link>
            )}
            <button
                onClick={handleLogout}
                className="px-4 py-2 rounded-lg text-sm font-medium text-destructive hover:bg-destructive/10 transition-colors"
            >
                Logout
            </button>
        </div>
    );
}

function MobileAuthButtons({ onAction }: { onAction: () => void }) {
    const [isAuthenticated, setIsAuthenticated] = useState(false);
    const [user, setUser] = useState<any>(null);
    const router = useRouter();

    useEffect(() => {
        const token = localStorage.getItem("token");
        const userData = localStorage.getItem("user");
        if (token && userData) {
            setIsAuthenticated(true);
            setUser(JSON.parse(userData));
        }
    }, []);

    const handleLogout = () => {
        localStorage.removeItem("token");
        localStorage.removeItem("user");
        window.dispatchEvent(new Event('auth-change'));
        window.dispatchEvent(new Event('storage'));
        setIsAuthenticated(false);
        onAction();
        router.push("/");
    };

    if (!isAuthenticated) {
        return (
            <div className="flex flex-col gap-2 p-2">
                <Link href="/login" onClick={onAction}>
                    <button className="w-full px-4 py-2 rounded-lg text-sm font-medium border border-border hover:bg-muted transition-colors">
                        Login
                    </button>
                </Link>
                <Link href="/register" onClick={onAction}>
                    <button className="w-full px-4 py-2 rounded-lg text-sm font-medium bg-primary text-primary-foreground hover:opacity-90 transition-opacity">
                        Register
                    </button>
                </Link>
            </div>
        );
    }

    return (
        <div className="flex flex-col gap-2 p-2">
            <div className="text-sm font-medium px-2 py-1 text-muted-foreground">
                Signed in as {user?.username}
            </div>
            <Link href="/profile" onClick={onAction}>
                <button className="w-full px-4 py-2 rounded-lg text-sm font-medium bg-primary/10 text-primary hover:bg-primary/20 transition-colors text-left">
                    My Profile
                </button>
            </Link>
            {user?.role === 'admin' && (
                <Link href="/admin" onClick={onAction}>
                    <button className="w-full px-4 py-2 rounded-lg text-sm font-medium bg-muted text-foreground hover:bg-muted/80 transition-colors text-left">
                        Admin Dashboard
                    </button>
                </Link>
            )}
            <button
                onClick={handleLogout}
                className="w-full px-4 py-2 rounded-lg text-sm font-medium text-destructive hover:bg-destructive/10 transition-colors text-left"
            >
                Logout
            </button>
        </div>
    );
}

export function Navbar() {
    const pathname = usePathname();
    const { theme, toggleTheme } = useTheme();
    const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

    return (
        <nav className="sticky top-0 z-50 border-b border-border/50 bg-card/60 backdrop-blur-xl shadow-sm">
            <div className="container mx-auto px-4">
                <div className="flex h-16 items-center justify-between">
                    {/* Logo */}
                    <Link href="/" className="flex items-center gap-2">
                        <div className="relative flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-primary to-purple-500">
                            <svg
                                className="h-6 w-6 text-white"
                                fill="none"
                                stroke="currentColor"
                                viewBox="0 0 24 24"
                            >
                                <path
                                    strokeLinecap="round"
                                    strokeLinejoin="round"
                                    strokeWidth={2}
                                    d="M3 15a4 4 0 004 4h9a5 5 0 10-.1-9.999 5.002 5.002 0 10-9.78 2.096A4.001 4.001 0 003 15z"
                                />
                            </svg>
                        </div>
                        <span className="text-xl font-bold bg-gradient-to-r from-primary to-purple-500 bg-clip-text text-transparent">
                            AQI System
                        </span>
                    </Link>

                    {/* Desktop Nav */}
                    <div className="hidden md:flex items-center gap-1">
                        {navLinks.map((link) => (
                            <Link
                                key={link.href}
                                href={link.href}
                                className={`px-4 py-2 rounded-lg text-sm font-medium transition-all ${pathname === link.href
                                    ? "bg-primary text-primary-foreground"
                                    : "text-muted-foreground hover:text-foreground hover:bg-muted"
                                    }`}
                            >
                                {link.label}
                            </Link>
                        ))}
                    </div>

                    {/* Right side */}
                    <div className="flex items-center gap-2">
                        {/* Auth Buttons */}
                        <div className="hidden md:flex items-center gap-2 mr-2">
                            {/* This will be hydrated on client side */}
                            <AuthButtons />
                        </div>

                        {/* Theme Toggle */}
                        <button
                            onClick={toggleTheme}
                            className="p-2 rounded-lg hover:bg-muted transition-colors"
                            aria-label="Toggle theme"
                        >
                            {theme === "dark" ? (
                                <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364 6.364l-.707-.707M6.343 6.343l-.707-.707m12.728 0l-.707.707M6.343 17.657l-.707.707M16 12a4 4 0 11-8 0 4 4 0 018 0z" />
                                </svg>
                            ) : (
                                <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M20.354 15.354A9 9 0 018.646 3.646 9.003 9.003 0 0012 21a9.003 9.003 0 008.354-5.646z" />
                                </svg>
                            )}
                        </button>

                        {/* Mobile menu button */}
                        <button
                            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
                            className="md:hidden p-2 rounded-lg hover:bg-muted transition-colors"
                            aria-label="Toggle menu"
                        >
                            <svg className="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                {mobileMenuOpen ? (
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                                ) : (
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
                                )}
                            </svg>
                        </button>
                    </div>
                </div>

                {/* Mobile Menu */}
                {mobileMenuOpen && (
                    <div className="md:hidden py-4 border-t border-border animate-slide-up">
                        <div className="flex flex-col gap-2">
                            {navLinks.map((link) => (
                                <Link
                                    key={link.href}
                                    href={link.href}
                                    onClick={() => setMobileMenuOpen(false)}
                                    className={`px-4 py-2 rounded-lg text-sm font-medium transition-all ${pathname === link.href
                                        ? "bg-primary text-primary-foreground"
                                        : "text-muted-foreground hover:text-foreground hover:bg-muted"
                                        }`}
                                >
                                    {link.label}
                                </Link>
                            ))}
                            <div className="border-t border-border my-2 pt-2">
                                <MobileAuthButtons onAction={() => setMobileMenuOpen(false)} />
                            </div>
                        </div>
                    </div>
                )}
            </div>
        </nav>
    );
}
