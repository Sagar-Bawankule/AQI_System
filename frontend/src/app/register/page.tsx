"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

const healthConditions = [
    "None", "Asthma", "Heart Disease", "Lung Issues", "Diabetes", "COPD", "Bronchitis"
];

export default function RegisterPage() {
    const router = useRouter();
    const [formData, setFormData] = useState({
        username: "",
        email: "",
        password: "",
        full_name: "",
        location: "",
        age: "",
        health_conditions: ["None"],
        is_smoker: false
    });
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setLoading(true);
        setError("");

        try {
            const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

            const response = await fetch(`${API_URL}/api/auth/register`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    ...formData,
                    age: formData.age ? parseInt(formData.age) : null
                })
            });

            if (!response.ok) {
                const data = await response.json();
                throw new Error(data.detail || "Registration failed");
            }

            // Auto-login after registration
            const loginBody = new URLSearchParams();
            loginBody.append("username", formData.username);
            loginBody.append("password", formData.password);

            const loginResponse = await fetch(`${API_URL}/api/auth/login`, {
                method: "POST",
                headers: { "Content-Type": "application/x-www-form-urlencoded" },
                body: loginBody
            });

            if (loginResponse.ok) {
                const loginData = await loginResponse.json();
                localStorage.setItem("token", loginData.access_token);
                localStorage.setItem("user", JSON.stringify(loginData.user));
                // Dispatch event to update navbar
                window.dispatchEvent(new Event('auth-change'));
                window.dispatchEvent(new Event('storage'));
                router.push("/");
            } else {
                router.push("/login");
            }
        } catch (err: any) {
            setError(err.message);
        } finally {
            setLoading(false);
        }
    };

    const handleConditionChange = (condition: string, checked: boolean) => {
        let newConditions = [...formData.health_conditions];

        if (checked) {
            // Remove 'None' if selecting a condition
            if (condition !== "None") {
                newConditions = newConditions.filter(c => c !== "None");
                newConditions.push(condition);
            } else {
                // If selecting 'None', clear others
                newConditions = ["None"];
            }
        } else {
            newConditions = newConditions.filter(c => c !== condition);
            if (newConditions.length === 0) newConditions = ["None"];
        }

        setFormData({ ...formData, health_conditions: newConditions });
    };

    return (
        <div className="min-h-screen pt-20 pb-10 flex items-center justify-center p-4">
            <div className="bg-card border border-border/50 rounded-2xl p-8 max-w-2xl w-full shadow-lg backdrop-blur-xl">
                <h1 className="text-3xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-primary to-purple-500 mb-6">Create Account</h1>

                <form onSubmit={handleSubmit} className="space-y-4">
                    {/* Basic Info */}
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <div className="space-y-2">
                            <label className="text-sm font-medium">Username</label>
                            <input type="text" placeholder="Username" required
                                className="w-full p-2 rounded-lg bg-muted/50 border border-border focus:border-primary focus:ring-1 focus:ring-primary outline-none transition-colors"
                                value={formData.username}
                                onChange={(e) => setFormData({ ...formData, username: e.target.value })} />
                        </div>
                        <div className="space-y-2">
                            <label className="text-sm font-medium">Email</label>
                            <input type="email" placeholder="Email" required
                                className="w-full p-2 rounded-lg bg-muted/50 border border-border focus:border-primary focus:ring-1 focus:ring-primary outline-none transition-colors"
                                value={formData.email}
                                onChange={(e) => setFormData({ ...formData, email: e.target.value })} />
                        </div>
                    </div>

                    <div className="space-y-2">
                        <label className="text-sm font-medium">Password</label>
                        <input type="password" placeholder="Password (min 6 characters)" required
                            className="w-full p-2 rounded-lg bg-muted/50 border border-border focus:border-primary focus:ring-1 focus:ring-primary outline-none transition-colors"
                            value={formData.password}
                            onChange={(e) => setFormData({ ...formData, password: e.target.value })} />
                    </div>

                    <div className="space-y-2">
                        <label className="text-sm font-medium">Full Name (Optional)</label>
                        <input type="text" placeholder="Full Name"
                            className="w-full p-2 rounded-lg bg-muted/50 border border-border focus:border-primary focus:ring-1 focus:ring-primary outline-none transition-colors"
                            value={formData.full_name}
                            onChange={(e) => setFormData({ ...formData, full_name: e.target.value })} />
                    </div>

                    {/* Health Parameters */}
                    <div className="border-t border-border pt-6 mt-6">
                        <h3 className="font-semibold mb-4 text-primary">Health Information <span className="text-muted-foreground text-sm font-normal">(for personalized alerts)</span></h3>

                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
                            <div className="space-y-2">
                                <label className="text-sm font-medium">Location</label>
                                <input type="text" placeholder="City" required
                                    className="w-full p-2 rounded-lg bg-muted/50 border border-border focus:border-primary focus:ring-1 focus:ring-primary outline-none transition-colors"
                                    value={formData.location}
                                    onChange={(e) => setFormData({ ...formData, location: e.target.value })} />
                            </div>
                            <div className="space-y-2">
                                <label className="text-sm font-medium">Age (Optional)</label>
                                <input type="number" placeholder="Age" min="1" max="120"
                                    className="w-full p-2 rounded-lg bg-muted/50 border border-border focus:border-primary focus:ring-1 focus:ring-primary outline-none transition-colors"
                                    value={formData.age}
                                    onChange={(e) => setFormData({ ...formData, age: e.target.value })} />
                            </div>
                        </div>

                        <div className="mb-4">
                            <label className="block text-sm font-medium mb-2">Health Conditions</label>
                            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                                {healthConditions.map(condition => (
                                    <label key={condition} className="flex items-center gap-2 p-2 rounded-lg border border-border/50 hover:bg-muted/50 cursor-pointer transition-colors">
                                        <input type="checkbox"
                                            className="rounded border-gray-300 text-primary focus:ring-primary"
                                            checked={formData.health_conditions.includes(condition)}
                                            onChange={(e) => handleConditionChange(condition, e.target.checked)} />
                                        <span className="text-sm">{condition}</span>
                                    </label>
                                ))}
                            </div>
                        </div>

                        <label className="flex items-center gap-2 p-3 rounded-lg bg-muted/30 border border-border/50 cursor-pointer hover:bg-muted/50 transition-colors">
                            <input type="checkbox"
                                className="rounded border-gray-300 text-primary focus:ring-primary h-4 w-4"
                                checked={formData.is_smoker}
                                onChange={(e) => setFormData({ ...formData, is_smoker: e.target.checked })} />
                            <span className="text-sm font-medium">I am a smoker</span>
                        </label>
                    </div>

                    {error && <div className="text-red-500 text-sm bg-red-500/10 p-3 rounded-lg border border-red-500/20">{error}</div>}

                    <button type="submit" disabled={loading}
                        className="w-full py-3 rounded-xl bg-gradient-to-r from-primary to-purple-500 text-white font-semibold hover:shadow-lg hover:shadow-primary/25 hover:opacity-90 transition-all disabled:opacity-50">
                        {loading ? "Creating Account..." : "Create Account"}
                    </button>

                    <p className="text-center text-sm text-muted-foreground mt-4">
                        Already have an account? <Link href="/login" className="text-primary hover:underline font-medium">Login</Link>
                    </p>
                </form>
            </div>
        </div>
    );
}
