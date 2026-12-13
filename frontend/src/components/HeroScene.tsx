import { money } from '../format';
import { CountUp } from './Reveal';
import { Icon } from './Icons';
import { CityMap } from './Illustrations';

const PLAN = ['Concept', 'Market', 'Location', 'Menu ideas', 'Start-up cost', 'Risks'];

/** The animated "product collage" in the landing hero. Everything here is illustrative sample data. */
export default function HeroScene() {
  return (
    <div className="scene" aria-hidden="true">
      <div className="scene-map">
        <CityMap />
        <span className="sample-tag">Illustrative sample</span>
      </div>

      <div className="fcard fc-a">
        <span className="fc-label">Competitors within 1 km</span>
        <b className="fc-big"><CountUp value={24} /></b>
        <div className="gbar"><i className="gA" style={{ width: '58%' }} /><i className="gB" style={{ width: '25%' }} /><i className="gC" style={{ width: '8%' }} /><i className="gN" style={{ width: '9%' }} /></div>
      </div>

      <div className="fcard fc-b">
        <span className="fc-label">Median household income</span>
        <b className="fc-big"><CountUp value={128000} format={money} /></b>
        <small>Source: NYC Open Data</small>
      </div>

      <div className="fcard fc-c">
        <div className="bub u">Is this a good spot for ramen?</div>
        <div className="bub a">
          <span className="typing typing-hide"><i /><i /><i /></span>
          <span className="answer">Strong foot traffic and only a few ramen shops nearby.</span>
        </div>
      </div>

      <div className="fcard fc-d">
        <span className="fc-label"><Icon name="doc" size={14} /> Business plan</span>
        <ul>
          {PLAN.map((s, i) => (
            <li key={s} style={{ animationDelay: `${1400 + i * 260}ms` }}><Icon name="check" size={13} /> {s}</li>
          ))}
        </ul>
      </div>
    </div>
  );
}
