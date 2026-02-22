"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";

const healthConditions = [
    "None", "Asthma", "Heart Disease", "Lung Issues", "Diabetes", "COPD", "Bronchitis"
];

export default function ProfilePage() {
    const router = useRouter();
    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);
    const [error, setError] = useState("");
    const [success, setSuccess] = useState("");

    const [formData, setFormData] = useState({
        username: "",
        email: "",
        full_name: "",
        location: "",
        age: "",
        health_conditions: ["None"],
        is_smoker: false
    });

    useEffect(() => {
        // Check if logged in
        const token = localStorage.getItem("token");
        if (!token) {
            router.push("/login");
            return;
        }

        // Load user data
        const userData = localStorage.getItem("user");
        if (userData) {
            const user = JSON.parse(userData);
            setFormData({
                username: user.username || "",
                email: user.email || "",
                full_name: user.full_name || "",
                location: user.location || "",
                age: user.age ? String(user.age) : "",
                health_conditions: user.health_conditions || ["None"],
                is_smoker: user.is_smoker || false
            });
        }
        setLoading(false);
    }, [router]);

    const handleConditionChange = (condition: string, checked: boolean) => {
        let newConditions = [...formData.health_conditions];

        if (checked) {
            if (condition !== "None") {
                newConditions = newConditions.filter(c => c !== "None");
                if (!newConditions.includes(condition)) {
                    newConditions.push(condition);
                }
            } else {
                newConditions = ["None"];
            }
        } else {
            newConditions = newConditions.filter(c => c !== condition);
            if (newConditions.length === 0) newConditions = ["None"];
        }

        setFormData({ ...formData, health_conditions: newConditions });
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setSaving(true);
        setError("");
        setSuccess("");

        try {
            const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
            const token = localStorage.getItem("token");

            const response = await fetch(`${API_URL}/api/auth/me`, {
                method: "PUT",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${token}`
                },
                body: JSON.stringify({
                    full_name: formData.full_name || null,
                    location: formData.location || null,
                    age: formData.age ? parseInt(formData.age) : null,
                    health_conditions: formData.health_conditions,
                    is_smoker: formData.is_smoker
                })
            });

            if (!response.ok) {
                const data = await response.json();
                throw new Error(data.detail || "Failed to update profile");
            }

            const updatedUser = await response.json();

            // Update local storage
            localStorage.setItem("user", JSON.stringify(updatedUser));
            window.dispatchEvent(new Event('auth-change'));

            setSuccess("Profile updated successfully!");

            // Refresh health risk assessment
            setTimeout(() => {
                window.location.reload();
            }, 1500);

        } catch (err: any) {
            setError(err.message);
        } finally {
            setSaving(false);
        }
    };

    if (loading) {
        return (
            <div className="min-h-screen pt-20 flex items-center justify-center">
                <div className="animate-spin h-8 w-8 border-4 border-primary border-t-transparent rounded-full"></div>
            </div>
        );
    }

    return (
        <div className="min-h-screen pt-20 pb-10 px-4">
            <div className="container mx-auto max-w-2xl">
                <div className="bg-card border border-border/50 rounded-2xl p-8 shadow-lg backdrop-blur-xl">

                    {/* Header */}
                    <div className="flex items-center justify-between mb-6">
                        <h1 className="text-3xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-primary to-purple-500">
                            My Profile
                        </h1>
                        <Link href="/" className="text-sm text-muted-foreground hover:text-foreground transition-colors">
                            ← Back to Dashboard
                        </Link>
                    </div>

                    <form onSubmit={handleSubmit} className="space-y-6">

                        {/* Basic Info Section */}
                        <div className="space-y-4">
                            <h2 className="text-lg font-semibold text-foreground border-b border-border pb-2">
                                Account Information
                            </h2>

                            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                <div className="space-y-2">
                                    <label className="text-sm font-medium text-muted-foreground">Username</label>
                                    <input type="text" disabled
                                        className="w-full p-3 rounded-lg bg-muted/30 border border-border text-muted-foreground cursor-not-allowed"
                                        value={formData.username} />
                                    <p className="text-xs text-muted-foreground">Username cannot be changed</p>
                                </div>
                                <div className="space-y-2">
                                    <label className="text-sm font-medium text-muted-foreground">Email</label>
                                    <input type="email" disabled
                                        className="w-full p-3 rounded-lg bg-muted/30 border border-border text-muted-foreground cursor-not-allowed"
                                        value={formData.email} />
                                </div>
                            </div>

                            <div className="space-y-2">
                                <label className="text-sm font-medium">Full Name</label>
                                <input type="text" placeholder="Your full name"
                                    className="w-full p-3 rounded-lg bg-muted/50 border border-border focus:border-primary focus:ring-1 focus:ring-primary outline-none transition-colors"
                                    value={formData.full_name}
                                    onChange={(e) => setFormData({ ...formData, full_name: e.target.value })} />
                            </div>
                        </div>

                        {/* Health Profile Section */}
                        <div className="space-y-4">
                            <h2 className="text-lg font-semibold text-foreground border-b border-border pb-2 flex items-center gap-2">
                                <span className="text-red-500">❤️</span>
                                Health Profile
                            </h2>
                            <p className="text-sm text-muted-foreground">
                                Your health information helps us provide personalized AQI alerts and recommendations.
                            </p>

                            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                <div className="space-y-2">
                                    <label className="text-sm font-medium">Location</label>
                                    <input type="text" placeholder="Your city (e.g., Delhi, Mumbai)"
                                        className="w-full p-3 rounded-lg bg-muted/50 border border-border focus:border-primary focus:ring-1 focus:ring-primary outline-none transition-colors"
                                        value={formData.location}
                                        onChange={(e) => setFormData({ ...formData, location: e.target.value })} />
                                    <p className="text-xs text-muted-foreground">Used for location-based AQI alerts</p>
                                </div>
                                <div className="space-y-2">
                                    <label className="text-sm font-medium">Age</label>
                                    <input type="number" placeholder="Your age" min="1" max="120"
                                        className="w-full p-3 rounded-lg bg-muted/50 border border-border focus:border-primary focus:ring-1 focus:ring-primary outline-none transition-colors"
                                        value={formData.age}
                                        onChange={(e) => setFormData({ ...formData, age: e.target.value })} />
                                </div>
                            </div>

                            <div className="space-y-2">
                                <label className="text-sm font-medium">Health Conditions</label>
                                <p className="text-xs text-muted-foreground mb-2">
                                    Select any conditions that apply to you for personalized risk assessment
                                </p>
                                <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                                    {healthConditions.map(condition => (
                                        <label key={condition}
                                            className={`flex items-center gap-2 p-3 rounded-lg border cursor-pointer transition-all
                                                ${formData.health_conditions.includes(condition)
                                                    ? 'border-primary bg-primary/10 text-foreground'
                                                    : 'border-border hover:bg-muted/50'}`}>
                                            <input type="checkbox"
                                                className="rounded border-gray-300 text-primary focus:ring-primary"
                                                checked={formData.health_conditions.includes(condition)}
                                                onChange={(e) => handleConditionChange(condition, e.target.checked)} />
                                            <span className="text-sm">{condition}</span>
                                        </label>
                                    ))}
                                </div>
                            </div>

                            <label className={`flex items-center gap-3 p-4 rounded-lg border cursor-pointer transition-all
                                ${formData.is_smoker
                                    ? 'border-orange-500 bg-orange-500/10'
                                    : 'border-border hover:bg-muted/50'}`}>
                                <input type="checkbox"
                                    className="rounded border-gray-300 text-orange-500 focus:ring-orange-500 h-5 w-5"
                                    checked={formData.is_smoker}
                                    onChange={(e) => setFormData({ ...formData, is_smoker: e.target.checked })} />
                                <div>
                                    <span className="text-sm font-medium">🚬 I am a smoker</span>
                                    <p className="text-xs text-muted-foreground">Smoking increases sensitivity to air pollution</p>
                                </div>
                            </label>
                        </div>

                        {/* Messages */}
                        {error && (
                            <div className="text-red-500 text-sm bg-red-500/10 p-3 rounded-lg border border-red-500/20 flex items-center gap-2">
                                <span>❌</span> {error}
                            </div>
                        )}

                        {success && (
                            <div className="text-green-500 text-sm bg-green-500/10 p-3 rounded-lg border border-green-500/20 flex items-center gap-2">
                                <span>✅</span> {success}
                            </div>
                        )}

                        {/* Submit Button */}
                        <button type="submit" disabled={saving}
                            className="w-full py-3 rounded-xl bg-gradient-to-r from-primary to-purple-500 text-white font-semibold hover:shadow-lg hover:shadow-primary/25 hover:opacity-90 transition-all disabled:opacity-50 flex items-center justify-center gap-2">
                            {saving ? (
                                <>
                                    <span className="animate-spin h-5 w-5 border-2 border-white border-t-transparent rounded-full"></span>
                                    Saving...
                                </>
                            ) : (
                                <>Save Profile</>
                            )}
                        </button>
                    </form>
                </div>
            </div>
        </div>
    );
}
