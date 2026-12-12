import { Link } from 'react-router-dom';
import { useAuth } from '../auth/AuthContext';
import { SiteFooter, SiteHeader } from '../components/Layout';
import HeroScene from '../components/HeroScene';
import { Icon } from '../components/Icons';
import type { IconName } from '../components/Icons';
import { CityMap, Skyline } from '../components/Illustrations';
import { Reveal } from '../components/Reveal';
import { spotlight } from '../hooks';

const CUISINES = [
  ['🍝', 'Italian'], ['🍣', 'Japanese'], ['🌮', 'Mexican'], ['🍜', 'Thai'], ['🍛', 'Indian'], ['🥡', 'Chinese'],
  ['🍕', 'Pizza'], ['☕', 'Cafe'], ['🍔', 'American'], ['🥙', 'Greek'], ['🍲', 'Korean'], ['🥐', 'Bakery'],
];

const STEPS: { icon: IconName; title: string; text: string }[] = [
  { icon: 'utensils', title: 'Describe your venture', text: 'Pick a cuisine, set your budget and seats, and tell us where you want to open.' },
  { icon: 'target', title: 'Analyze the location', text: 'See competitors, income, population and foot traffic around the address on a live map.' },
  { icon: 'spark', title: 'Plan, ask, export', text: 'Generate the six-section plan, question the AI advisor, and export to PDF or DOCX.' },
];

const WORDS = ['Know', 'the', 'block', 'before', 'you', 'open', 'the', 'doors.'];

export default function Landing() {
  const { user } = useAuth();
  const start = user ? '/ventures/new' : '/register';

  return (
    <div className="landing">
      <SiteHeader overlay />

      <header className="hero">
        <span className="orb o1" /><span className="orb o2" />
        <div className="wrap hero-grid">
          <div className="hero-copy">
            <span className="eyebrow"><i className="live" /> Powered by NYC Open Data</span>
            <h1 aria-label="Know the block before you open the doors.">
              {WORDS.map((w, i) => (
                <span key={i} className="w" aria-hidden="true">
                  <span className={w === 'block' ? 'grad' : undefined} style={{ animationDelay: `${120 + i * 90}ms` }}>{w}</span>
                </span>
              ))}
            </h1>
            <p className="lead">
              VentureTable maps your competition, income and foot traffic around any address, then writes your
              business plan and answers your questions. Every number traced to its source.
            </p>
            <div className="hero-cta">
              <Link to={start} className="btn amber lg">{user ? 'Start a new venture' : 'Get started free'} <Icon name="arrow" size={18} /></Link>
              {user ? <Link to="/ventures" className="btn ghost-light lg">My ventures</Link> : <a href="#how" className="btn ghost-light lg">See how it works</a>}
            </div>
            <ul className="trust-row">
              <li><Icon name="check" size={16} /> Sources cited</li>
              <li><Icon name="check" size={16} /> Numbers verified</li>
              <li><Icon name="check" size={16} /> PDF, DOCX and JSON export</li>
            </ul>
          </div>
          <HeroScene />
        </div>
        <Skyline className="hero-sky" />
      </header>

      <div className="marquee" aria-label="Works for every cuisine">
        <div className="marquee-track">
          {[...CUISINES, ...CUISINES].map(([e, n], i) => (
            <span key={i} className="mq-item"><b>{e}</b> {n}</span>
          ))}
        </div>
      </div>

      <section id="features" className="section light">
        <div className="wrap">
          <Reveal className="section-head">
            <span className="kicker">What you get</span>
            <h2>Everything you need to decide with confidence</h2>
            <p>From the first idea to a plan you can take to a lender.</p>
          </Reveal>
          <div className="bento">
            <Reveal className="bcard wide" delay={0}>
              <div className="bcard-in" onMouseMove={spotlight}>
                <div className="bcard-text">
                  <span className="bicon"><Icon name="pin" size={22} /></span>
                  <h3>Location intelligence</h3>
                  <p>Competitors, median income, population and foot traffic around any address, on an interactive map with inspection grades.</p>
                </div>
                <div className="bcard-art map-art"><CityMap /></div>
              </div>
            </Reveal>
            <Reveal className="bcard" delay={90}>
              <div className="bcard-in" onMouseMove={spotlight}>
                <span className="bicon"><Icon name="doc" size={22} /></span>
                <h3>Business plan in minutes</h3>
                <p>Concept, market, location, menu, start-up cost and risks, ready to download.</p>
                <div className="doc-art" aria-hidden="true"><i /><i /><i className="s" /><i /><i className="s" /></div>
              </div>
            </Reveal>
            <Reveal className="bcard" delay={0}>
              <div className="bcard-in" onMouseMove={spotlight}>
                <span className="bicon"><Icon name="chat" size={22} /></span>
                <h3>An advisor that knows your data</h3>
                <p>Ask follow-up questions and get answers grounded in your venture and the area analysis.</p>
                <div className="chat-art" aria-hidden="true"><span className="bub u">What are the main risks?</span><span className="bub a">Rent and nearby competition.</span></div>
              </div>
            </Reveal>
            <Reveal className="bcard wide dark" delay={90}>
              <div className="bcard-in" onMouseMove={spotlight}>
                <div className="bcard-text">
                  <span className="bicon"><Icon name="shield" size={22} /></span>
                  <h3>Numbers you can trust</h3>
                  <p>The AI writes the words. Every figure must exist in the data, or the section is flagged for review.</p>
                </div>
                <ul className="check-art" aria-hidden="true">
                  <li><Icon name="check" size={15} /> Competitors within 1 km</li>
                  <li><Icon name="check" size={15} /> Median household income</li>
                  <li><Icon name="check" size={15} /> Rent, equipment, staff bands</li>
                </ul>
              </div>
            </Reveal>
          </div>
        </div>
      </section>

      <section id="trust" className="section paper">
        <div className="wrap split">
          <Reveal>
            <span className="kicker">Built for honesty</span>
            <h2>Every figure is checked against the data</h2>
            <p className="muted-lg">
              Language models are good at writing and bad at arithmetic. VentureTable lets the model write only
              the text. A validator then compares each number with the facts we pulled from open data.
            </p>
            <ul className="ticks">
              <li><Icon name="check" size={18} /> Numbers that match the data are accepted.</li>
              <li><Icon name="alert" size={18} /> Anything else is flagged for you to review.</li>
              <li><Icon name="doc" size={18} /> Sources and dates are listed with each section.</li>
            </ul>
          </Reveal>
          <Reveal delay={120}>
            <div className="demo-card">
              <span className="sample-tag dark">Illustrative sample</span>
              <h4>Market</h4>
              <p>
                There are <mark className="ok">24</mark> competitors within 1 km and the median
                household income is <mark className="ok">$128,000</mark>. We expect{' '}
                <mark className="bad">$310,000</mark> in first-year revenue.
              </p>
              <div className="demo-legend">
                <span><i className="ok" /> Matches the data</span>
                <span><i className="bad" /> Not found in the data</span>
              </div>
              <div className="demo-foot"><Icon name="alert" size={16} /> 1 figure could not be verified. Please review it.</div>
            </div>
          </Reveal>
        </div>
      </section>

      <section id="how" className="section dark">
        <div className="wrap">
          <Reveal className="section-head on-dark">
            <span className="kicker">How it works</span>
            <h2>From idea to plan in three steps</h2>
          </Reveal>
          <ol className="steps">
            {STEPS.map((s, i) => (
              <li key={s.title}>
                <Reveal delay={i * 140}>
                  <span className="step-n">{i + 1}</span>
                  <div className="step-ic"><Icon name={s.icon} size={24} /></div>
                  <h3>{s.title}</h3>
                  <p>{s.text}</p>
                </Reveal>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <section className="cta-wrap">
        <Reveal className="cta">
          <h2>Your next restaurant starts with a better location.</h2>
          <p>Create a venture, pick an address and get your first analysis in a couple of minutes.</p>
          <Link to={start} className="btn amber lg">{user ? 'Start a new venture' : 'Create your free account'} <Icon name="arrow" size={18} /></Link>
          <Skyline className="cta-sky" />
        </Reveal>
      </section>

      <SiteFooter />
    </div>
  );
}
