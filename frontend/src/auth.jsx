import { createContext, useContext, useState } from "react";
import { api } from "./api.js";

const Ctx = createContext(null);
export const useAuth = () => useContext(Ctx);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => JSON.parse(localStorage.getItem("user") || "null"));

  async function login(email, password) {
    const { data } = await api.login(email, password);
    localStorage.setItem("token", data.access_token);
    localStorage.setItem("user", JSON.stringify(data.user));
    setUser(data.user);
  }
  function logout() { localStorage.clear(); setUser(null); }

  return <Ctx.Provider value={{ user, login, logout }}>{children}</Ctx.Provider>;
}
