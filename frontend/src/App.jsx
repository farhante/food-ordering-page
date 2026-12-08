import { useMemo, useState } from 'react';
import { ShoppingBag, Menu as MenuIcon, X, Plus, Minus, Trash2, ArrowRight, MapPin, Flame } from 'lucide-react';
import { categories, products } from './data/menu.js';

const money = value => `Rs. ${Number(value).toLocaleString('en-PK')}`;

export default function App() {
  const [category,setCategory]=useState('All');
  const [cart,setCart]=useState([]);
  const [cartOpen,setCartOpen]=useState(false);
  const [mobileOpen,setMobileOpen]=useState(false);
  const shown=useMemo(()=>category==='All'?products:products.filter(p=>p.category===category),[category]);
  const count=cart.reduce((n,p)=>n+p.quantity,0);
  const total=cart.reduce((n,p)=>n+p.price*p.quantity,0);
  function add(product){setCart(items=>items.some(p=>p.id===product.id)?items.map(p=>p.id===product.id?{...p,quantity:p.quantity+1}:p):[...items,{...product,quantity:1}]);setCartOpen(true);}
  function quantity(id,delta){setCart(items=>items.map(p=>p.id===id?{...p,quantity:p.quantity+delta}:p).filter(p=>p.quantity>0));}
  return <div className="app-shell">
    <div className="top-strip"><span><Flame size={13}/> FRESH OFF THE GRILL</span><span>LAHORE · PAKISTAN</span><span>MADE FRESH TO ORDER</span></div>
    <header className="site-header">
      <a className="brand" href="#home"><span className="brand-mark">SH</span><span className="brand-name">SHAWARMA <b>HOUSE</b><small>TASTE OF TURKEY · LOVE OF LAHORE</small></span></a>
      <button className="mobile-toggle icon-button" onClick={()=>setMobileOpen(v=>!v)} aria-label="Toggle navigation">{mobileOpen?<X/>:<MenuIcon/>}</button>
      <nav className={mobileOpen?'main-nav open':'main-nav'}><a href="#home">Home</a><a href="#menu">Our Menu</a><a href="#story">Our Story</a><a href="#contact">Contact</a></nav>
      <button className="cart-button" onClick={()=>setCartOpen(true)}><ShoppingBag size={17}/> Your Order <span>{count}</span></button>
    </header>
    <main>
      <section className="hero" id="home"><div className="hero-shade"/><div className="hero-content"><p className="eyebrow"><i/> AUTHENTIC TURKISH-INSPIRED STREET FOOD</p><h1>WRAPPED IN<br/><em>TRADITION.</em></h1><p className="hero-copy">Freshly carved. Perfectly seasoned. Wrapped with love.<br/>Bring the taste of Turkey to the streets of Lahore.</p><div className="hero-actions"><a className="primary-button" href="#menu">EXPLORE THE MENU <ArrowRight size={17}/></a><a className="text-link" href="#story">OUR STORY</a></div><p className="hero-note">REAL FLAVOUR. NO SHORTCUTS.</p></div><div className="hero-stamp">FRESH · HOT · HALAL</div></section>
      <section className="feature-row"><div><Flame/><span><b>FRESHLY PREPARED</b><small>Made when you order</small></span></div><div><b>✦ BOLD TURKISH FLAVOUR</b></div><div><ShoppingBag/><span><b>MADE FOR SHARING</b><small>Good food, good company</small></span></div></section>
      <section className="menu-section section-wrap" id="menu"><div className="section-intro"><div><p className="eyebrow dark"><i/> THE GOOD STUFF</p><h2>THE <em>MENU</em></h2></div><p>Big flavour. Fresh ingredients.<br/>Find your new favourite.</p></div>
        <div className="category-list" aria-label="Filter menu">{categories.map(c=><button key={c} className={category===c?'category-chip active':'category-chip'} onClick={()=>setCategory(c)}>{c}</button>)}</div>
        <div className="menu-meta"><span>{category==='All'?'OUR CUSTOMER FAVOURITES':category.toUpperCase()}</span><span>{shown.length} ITEMS</span></div>
        <div className="product-grid">{shown.map(p=><article className="product-card" key={p.id}><div className="product-image-wrap"><img src={p.image} alt={p.name} loading="lazy"/>{p.tag&&<span className="product-tag">{p.tag}</span>}<button className="quick-add" onClick={()=>add(p)} aria-label={`Add ${p.name}`}><Plus/></button></div><div className="product-info"><div className="product-title-row"><h3>{p.name}</h3><strong>{money(p.price)}</strong></div><p>{p.description}</p><button className="add-link" onClick={()=>add(p)}>ADD TO ORDER <Plus size={14}/></button></div></article>)}</div>
      </section>
      <section className="story-section" id="story"><div className="story-image" role="img" aria-label="Shawarma food photography"/><div className="story-copy"><p className="eyebrow"><i/> OUR PHILOSOPHY</p><h2>A LITTLE BIT OF<br/><em>ISTANBUL.</em><br/>A LOT OF LAHORE.</h2><p>Inspired by the vibrant street-food culture of Turkey, Shawarma House brings together bold spices, fresh ingredients and the warmth of sharing a great meal.</p><a className="text-link light" href="#menu">FIND YOUR FAVOURITE <ArrowRight size={16}/></a></div></section>
      <section className="contact-section section-wrap" id="contact"><div><p className="eyebrow dark"><i/> COME HUNGRY</p><h2>YOUR NEXT BITE<br/><em>IS CALLING.</em></h2></div><div className="contact-card"><MapPin/><div><b>SHAWARMA HOUSE</b><p>Lahore, Pakistan</p><small>Restaurant address and contact details can be added before launch.</small></div></div></section>
    </main>
    <footer className="site-footer"><a href="#home">SHAWARMA <b>HOUSE</b></a><span>TASTE OF TURKEY · LOVE OF LAHORE</span><small>© {new Date().getFullYear()} Shawarma House. All rights reserved.</small></footer>
    {cartOpen&&<div className="drawer-backdrop" onMouseDown={e=>{if(e.target===e.currentTarget)setCartOpen(false)}}><aside className="cart-drawer" aria-label="Your order"><div className="drawer-header"><div><small>YOUR SELECTION</small><h2>Your Order ({count})</h2></div><button className="icon-button" onClick={()=>setCartOpen(false)} aria-label="Close cart"><X/></button></div>
      {cart.length===0?<div className="empty-cart"><ShoppingBag size={38}/><h3>Your cart is waiting</h3><p>Add something delicious from our menu.</p><button className="primary-button" onClick={()=>setCartOpen(false)}>EXPLORE MENU</button></div>:<><div className="cart-lines">{cart.map(p=><div className="cart-line" key={p.id}><img src={p.image} alt=""/><div className="cart-line-info"><b>{p.name}</b><small>{money(p.price)}</small><div className="quantity-control"><button onClick={()=>quantity(p.id,-1)} aria-label="Decrease"><Minus size={13}/></button><span>{p.quantity}</span><button onClick={()=>quantity(p.id,1)} aria-label="Increase"><Plus size={13}/></button></div></div><button className="remove-button" onClick={()=>setCart(items=>items.filter(x=>x.id!==p.id))} aria-label={`Remove ${p.name}`}><Trash2 size={16}/></button></div>)}</div><div className="cart-summary"><div><span>Subtotal</span><b>{money(total)}</b></div><small>Delivery charges, if applicable, will be confirmed at checkout.</small><button className="primary-button checkout-button" onClick={()=>window.alert('Checkout will be connected to the ordering API in a later development phase.')}>CONTINUE TO CHECKOUT <ArrowRight size={16}/></button></div></>}
    </aside></div>}
  </div>;
}