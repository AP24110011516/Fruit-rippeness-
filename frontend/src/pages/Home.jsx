import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { 
  Camera, PackageCheck, Leaf, 
  Settings2, Languages, Clock, ShoppingCart, Truck, AlertTriangle, Send, Mic, Info
} from 'lucide-react';

export default function Home() {
  const navigate = useNavigate();
  
  const [chatInput, setChatInput] = useState("");
  const [messages, setMessages] = useState([]);
  const [isRecording, setIsRecording] = useState(false);
  const [chatLoading, setChatLoading] = useState(false);

  const handleMicClick = () => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      alert("Microphone not supported in this browser");
      return;
    }
    const recognition = new SpeechRecognition();
    const currentLangStr = document.body.dataset.lang || 'en';
    
    if (currentLangStr === 'hi') recognition.lang = 'hi-IN';
    else if (currentLangStr === 'te') recognition.lang = 'te-IN';
    else recognition.lang = 'en-IN';

    recognition.onstart = () => setIsRecording(true);
    recognition.onend = () => setIsRecording(false);
    
    recognition.onresult = (event) => {
      setChatInput(event.results[0][0].transcript);
    };
    
    recognition.onerror = (event) => {
      alert("Microphone permission required");
      setIsRecording(false);
    };
    
    recognition.start();
  };

  const sendMessage = async () => {
    if (!chatInput.trim()) return;
    
    const textToSend = chatInput;
    setMessages(prev => [...prev, { role: 'user', text: textToSend }]);
    setChatInput("");
    setChatLoading(true);
    
    try {
      const res = await axios.post('http://localhost:8000/chat', { message: textToSend });
      setMessages(prev => [...prev, { role: 'bot', text: res.data.response }]);
    } catch (e) {
      setMessages(prev => [...prev, { role: 'bot', text: "Error connecting to AI assistant." }]);
    } finally {
      setChatLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-transparent pb-16">
      
      {/* Hero Section */}
      <section className="pt-12 pb-16 px-4 sm:px-6 lg:px-8 text-center max-w-4xl mx-auto">
        <div className="w-64 h-64 mx-auto mb-6 bg-agri-skyBlue rounded-full flex items-center justify-center overflow-hidden shadow-sm border-4 border-white">
          <div className="text-6xl" role="img" aria-label="Farmer with mango">👨‍🌾🥭</div>
        </div>
        
        <h1 className="text-4xl md:text-5xl font-extrabold text-agri-darkGreen mb-4 font-poppins">
          Check Fruit Ripeness <br className="hidden md:block"/>Instantly Using AI
        </h1>
        <p className="text-lg text-gray-700 font-medium mb-8 max-w-2xl mx-auto">
          Upload fruit image and get ripeness percentage and harvest timing suggestions. Works offline and in your local language!
        </p>
        
        <button 
          onClick={() => navigate('/image')}
          className="bg-agri-darkGreen text-white text-lg font-bold py-4 px-10 rounded-full shadow-lg hover:shadow-xl hover:bg-green-800 transition-all flex items-center justify-center mx-auto gap-3"
        >
          <Camera className="w-6 h-6" />
          Upload Fruit Image
        </button>
      </section>

      {/* How It Works Section */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 mb-16">
        <h2 className="text-2xl font-bold text-center text-agri-darkGreen mb-8">How It Works</h2>
        <div className="grid md:grid-cols-4 gap-4">
          {[
            { step: '1', title: 'Upload image', desc: 'Take a clear photo of the fruit' },
            { step: '2', title: 'Click predict', desc: 'Securely analyze with AI' },
            { step: '3', title: 'See result', desc: 'Get ripeness % immediately' },
            { step: '4', title: 'Get timing', desc: 'Suggests harvest timing automatically' },
          ].map((item) => (
            <div key={item.step} className="bg-white p-6 rounded-3xl shadow-sm border border-gray-100 flex flex-col items-center text-center relative">
              <div className="w-10 h-10 bg-agri-lightYellow text-agri-darkGreen font-black rounded-full flex items-center justify-center -mt-10 mb-4 shadow">
                {item.step}
              </div>
              <h3 className="font-bold text-gray-800 mb-2">{item.title}</h3>
              <p className="text-sm text-gray-600">{item.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Benefits Section */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 mb-16">
        <div className="grid md:grid-cols-4 gap-6">
          <div className="bg-agri-softGreen/50 p-6 rounded-3xl flex items-start gap-4">
            <Leaf className="w-8 h-8 text-agri-darkGreen flex-shrink-0 mt-1" />
            <div>
              <h4 className="font-bold text-gray-900 text-lg">Reduce Wastage</h4>
              <p className="text-sm text-gray-600 mt-1">Prevent spoiling by picking at the right time.</p>
            </div>
          </div>
          <div className="bg-agri-softGreen/50 p-6 rounded-3xl flex items-start gap-4">
            <PackageCheck className="w-8 h-8 text-agri-darkGreen flex-shrink-0 mt-1" />
            <div>
              <h4 className="font-bold text-gray-900 text-lg">Improve Timing</h4>
              <p className="text-sm text-gray-600 mt-1">Sell fruits when they are at their peak quality.</p>
            </div>
          </div>
          <div className="bg-agri-softGreen/50 p-6 rounded-3xl flex items-start gap-4">
            <Settings2 className="w-8 h-8 text-agri-darkGreen flex-shrink-0 mt-1" />
            <div>
              <h4 className="font-bold text-gray-900 text-lg">Easy for Farmers</h4>
              <p className="text-sm text-gray-600 mt-1">Simple design created for non-technical users.</p>
            </div>
          </div>
          <div className="bg-agri-softGreen/50 p-6 rounded-3xl flex items-start gap-4">
            <Languages className="w-8 h-8 text-agri-darkGreen flex-shrink-0 mt-1" />
            <div>
              <h4 className="font-bold text-gray-900 text-lg">Multilingual</h4>
              <p className="text-sm text-gray-600 mt-1">Works perfectly in English, Telugu, and Hindi.</p>
            </div>
          </div>
        </div>
      </section>

      {/* Support / Chatbot Section */}
      <section className="max-w-2xl mx-auto px-4 sm:px-6 lg:px-8 mb-10">
        <div className="bg-white p-6 sm:p-8 rounded-[2rem] shadow-sm border border-gray-100 flex flex-col h-[500px]">
          <h2 className="text-2xl font-bold text-gray-800 mb-2">Ask Farmer Chatbot</h2>
          <p className="text-gray-600 mb-4 font-medium">Have questions? We are here to help.</p>
          
          <div className="flex-1 overflow-y-auto mb-4 p-4 bg-gray-50 rounded-2xl flex flex-col gap-3">
            {messages.length === 0 ? (
              <div className="text-center text-gray-400 my-auto">
                <Info className="w-10 h-10 mx-auto mb-2 opacity-30" />
                <p>Try asking: "How to ripen mango faster?"</p>
              </div>
            ) : (
              messages.map((m, i) => (
                <div key={i} className={`max-w-[85%] px-4 py-3 rounded-2xl ${
                  m.role === 'user' 
                    ? 'bg-agri-darkGreen text-white self-end rounded-tr-sm' 
                    : 'bg-white border border-gray-100 text-gray-800 self-start shadow-sm rounded-tl-sm'
                }`}>
                  {m.text}
                </div>
              ))
            )}
            {chatLoading && (
              <div className="bg-white border border-gray-100 text-gray-500 self-start shadow-sm rounded-tl-sm px-4 py-3 rounded-2xl">
                Thinking...
              </div>
            )}
          </div>
          
          <div className="flex gap-2">
            <button 
              onClick={handleMicClick}
              className={`p-4 rounded-full transition-colors flex items-center justify-center shrink-0 ${isRecording ? 'bg-red-100 text-red-600 animate-pulse' : 'bg-gray-100 hover:bg-gray-200 text-gray-800'}`}
              title="Speak Question"
            >
              <Mic className="w-6 h-6" />
            </button>
            <input 
              type="text" 
              value={chatInput}
              onChange={(e) => setChatInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && sendMessage()}
              placeholder="Type your question..."
              className="flex-1 bg-gray-50 border border-gray-200 rounded-full px-6 py-4 outline-none focus:border-agri-darkGreen"
            />
            <button 
              onClick={sendMessage}
              disabled={!chatInput.trim() || chatLoading}
              className="bg-agri-lightYellow hover:bg-[#ffed70] text-amber-900 p-4 rounded-full transition-colors shrink-0 disabled:opacity-50"
            >
              <Send className="w-6 h-6" />
            </button>
          </div>
        </div>
      </section>

    </div>
  );
}
