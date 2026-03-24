import React, { useState, useEffect } from 'react';
import { NavLink } from 'react-router-dom';
import { Camera, Home, Globe } from 'lucide-react';

export default function Navbar() {
  const [lang, setLang] = useState('en');

  useEffect(() => {
    document.body.dataset.lang = lang;
  }, [lang]);

  const navItems = [
    { to: '/', icon: <Home className="w-5 h-5" />, label: 'Home' },
    { to: '/image', icon: <Camera className="w-5 h-5" />, label: 'Upload & Predict' }
  ];

  return (
    <nav className="sticky top-0 z-50 bg-white/90 backdrop-blur-md border-b border-gray-100 shadow-sm">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between h-16 items-center">
          
          {/* Left: Logo */}
          <div className="flex items-center gap-2">
            <span className="font-extrabold text-2xl tracking-tight text-agri-darkGreen flex items-center">
              FruitRipen AI <span className="ml-[2px] text-2xl">🌱</span>
            </span>
          </div>
          
          {/* Middle: Links */}
          <div className="flex-1 justify-center space-x-2 hidden md:flex">
             {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  `flex items-center gap-2 px-4 py-2 rounded-full font-semibold transition-all duration-200 ${
                    isActive 
                      ? 'bg-agri-softGreen text-agri-darkGreen shadow-sm' 
                      : 'text-gray-500 hover:bg-gray-50 hover:text-agri-darkGreen'
                  }`
                }
              >
                {item.icon}
                {item.label}
              </NavLink>
            ))}
          </div>

          {/* Right: Language Selector */}
          <div className="flex items-center space-x-2 bg-agri-softGreen px-3 py-1.5 rounded-full">
            <Globe className="w-4 h-4 text-agri-darkGreen" />
            <select
              value={lang}
              onChange={(e) => setLang(e.target.value)}
              className="bg-transparent border-none text-agri-darkGreen font-semibold outline-none cursor-pointer text-sm"
              style={{ paddingRight: '1rem' }}
            >
              <option value="en">English</option>
              <option value="hi">हिंदी</option>
              <option value="te">తెలుగు</option>
            </select>
          </div>
          
        </div>
      </div>
    </nav>
  );
}
