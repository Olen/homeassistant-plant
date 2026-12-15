/*! For license information please see flower-card.js.LICENSE.txt */
(()=>{"use strict";const e=globalThis,t=e.ShadowRoot&&(void 0===e.ShadyCSS||e.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,n=Symbol(),a=new WeakMap;class s{constructor(e,t,a){if(this._$cssResult$=!0,a!==n)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=e,this.t=t}get styleSheet(){let e=this.o;const n=this.t;if(t&&void 0===e){const t=void 0!==n&&1===n.length;t&&(e=a.get(n)),void 0===e&&((this.o=e=new CSSStyleSheet).replaceSync(this.cssText),t&&a.set(n,e))}return e}toString(){return this.cssText}}const i=(e,...t)=>{const a=1===e.length?e[0]:t.reduce((t,n,a)=>t+(e=>{if(!0===e._$cssResult$)return e.cssText;if("number"==typeof e)return e;throw Error("Value passed to 'css' function must be a 'css' function result: "+e+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(n)+e[a+1],e[0]);return new s(a,e,n)},r=(n,a)=>{if(t)n.adoptedStyleSheets=a.map(e=>e instanceof CSSStyleSheet?e:e.styleSheet);else for(const t of a){const a=document.createElement("style"),s=e.litNonce;void 0!==s&&a.setAttribute("nonce",s),a.textContent=t.cssText,n.appendChild(a)}},o=t?e=>e:e=>e instanceof CSSStyleSheet?(e=>{let t="";for(const n of e.cssRules)t+=n.cssText;return(e=>new s("string"==typeof e?e:e+"",void 0,n))(t)})(e):e,{is:l,defineProperty:c,getOwnPropertyDescriptor:d,getOwnPropertyNames:u,getOwnPropertySymbols:h,getPrototypeOf:g}=Object,p=globalThis,_=p.trustedTypes,m=_?_.emptyScript:"",f=p.reactiveElementPolyfillSupport,y=(e,t)=>e,w={toAttribute(e,t){switch(t){case Boolean:e=e?m:null;break;case Object:case Array:e=null==e?e:JSON.stringify(e)}return e},fromAttribute(e,t){let n=e;switch(t){case Boolean:n=null!==e;break;case Number:n=null===e?null:Number(e);break;case Object:case Array:try{n=JSON.parse(e)}catch(e){n=null}}return n}},b=(e,t)=>!l(e,t),v={attribute:!0,type:String,converter:w,reflect:!1,useDefault:!1,hasChanged:b};Symbol.metadata??=Symbol("metadata"),p.litPropertyMetadata??=new WeakMap;class $ extends HTMLElement{static addInitializer(e){this._$Ei(),(this.l??=[]).push(e)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(e,t=v){if(t.state&&(t.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(e)&&((t=Object.create(t)).wrapped=!0),this.elementProperties.set(e,t),!t.noAccessor){const n=Symbol(),a=this.getPropertyDescriptor(e,n,t);void 0!==a&&c(this.prototype,e,a)}}static getPropertyDescriptor(e,t,n){const{get:a,set:s}=d(this.prototype,e)??{get(){return this[t]},set(e){this[t]=e}};return{get:a,set(t){const i=a?.call(this);s?.call(this,t),this.requestUpdate(e,i,n)},configurable:!0,enumerable:!0}}static getPropertyOptions(e){return this.elementProperties.get(e)??v}static _$Ei(){if(this.hasOwnProperty(y("elementProperties")))return;const e=g(this);e.finalize(),void 0!==e.l&&(this.l=[...e.l]),this.elementProperties=new Map(e.elementProperties)}static finalize(){if(this.hasOwnProperty(y("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(y("properties"))){const e=this.properties,t=[...u(e),...h(e)];for(const n of t)this.createProperty(n,e[n])}const e=this[Symbol.metadata];if(null!==e){const t=litPropertyMetadata.get(e);if(void 0!==t)for(const[e,n]of t)this.elementProperties.set(e,n)}this._$Eh=new Map;for(const[e,t]of this.elementProperties){const n=this._$Eu(e,t);void 0!==n&&this._$Eh.set(n,e)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(e){const t=[];if(Array.isArray(e)){const n=new Set(e.flat(1/0).reverse());for(const e of n)t.unshift(o(e))}else void 0!==e&&t.push(o(e));return t}static _$Eu(e,t){const n=t.attribute;return!1===n?void 0:"string"==typeof n?n:"string"==typeof e?e.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(e=>this.enableUpdating=e),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(e=>e(this))}addController(e){(this._$EO??=new Set).add(e),void 0!==this.renderRoot&&this.isConnected&&e.hostConnected?.()}removeController(e){this._$EO?.delete(e)}_$E_(){const e=new Map,t=this.constructor.elementProperties;for(const n of t.keys())this.hasOwnProperty(n)&&(e.set(n,this[n]),delete this[n]);e.size>0&&(this._$Ep=e)}createRenderRoot(){const e=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return r(e,this.constructor.elementStyles),e}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(e=>e.hostConnected?.())}enableUpdating(e){}disconnectedCallback(){this._$EO?.forEach(e=>e.hostDisconnected?.())}attributeChangedCallback(e,t,n){this._$AK(e,n)}_$ET(e,t){const n=this.constructor.elementProperties.get(e),a=this.constructor._$Eu(e,n);if(void 0!==a&&!0===n.reflect){const s=(void 0!==n.converter?.toAttribute?n.converter:w).toAttribute(t,n.type);this._$Em=e,null==s?this.removeAttribute(a):this.setAttribute(a,s),this._$Em=null}}_$AK(e,t){const n=this.constructor,a=n._$Eh.get(e);if(void 0!==a&&this._$Em!==a){const e=n.getPropertyOptions(a),s="function"==typeof e.converter?{fromAttribute:e.converter}:void 0!==e.converter?.fromAttribute?e.converter:w;this._$Em=a;const i=s.fromAttribute(t,e.type);this[a]=i??this._$Ej?.get(a)??i,this._$Em=null}}requestUpdate(e,t,n,a=!1,s){if(void 0!==e){const i=this.constructor;if(!1===a&&(s=this[e]),n??=i.getPropertyOptions(e),!((n.hasChanged??b)(s,t)||n.useDefault&&n.reflect&&s===this._$Ej?.get(e)&&!this.hasAttribute(i._$Eu(e,n))))return;this.C(e,t,n)}!1===this.isUpdatePending&&(this._$ES=this._$EP())}C(e,t,{useDefault:n,reflect:a,wrapped:s},i){n&&!(this._$Ej??=new Map).has(e)&&(this._$Ej.set(e,i??t??this[e]),!0!==s||void 0!==i)||(this._$AL.has(e)||(this.hasUpdated||n||(t=void 0),this._$AL.set(e,t)),!0===a&&this._$Em!==e&&(this._$Eq??=new Set).add(e))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(e){Promise.reject(e)}const e=this.scheduleUpdate();return null!=e&&await e,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(const[e,t]of this._$Ep)this[e]=t;this._$Ep=void 0}const e=this.constructor.elementProperties;if(e.size>0)for(const[t,n]of e){const{wrapped:e}=n,a=this[t];!0!==e||this._$AL.has(t)||void 0===a||this.C(t,void 0,n,a)}}let e=!1;const t=this._$AL;try{e=this.shouldUpdate(t),e?(this.willUpdate(t),this._$EO?.forEach(e=>e.hostUpdate?.()),this.update(t)):this._$EM()}catch(t){throw e=!1,this._$EM(),t}e&&this._$AE(t)}willUpdate(e){}_$AE(e){this._$EO?.forEach(e=>e.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(e)),this.updated(e)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(e){return!0}update(e){this._$Eq&&=this._$Eq.forEach(e=>this._$ET(e,this[e])),this._$EM()}updated(e){}firstUpdated(e){}}$.elementStyles=[],$.shadowRootOptions={mode:"open"},$[y("elementProperties")]=new Map,$[y("finalized")]=new Map,f?.({ReactiveElement:$}),(p.reactiveElementVersions??=[]).push("2.1.2");const x=globalThis,k=e=>e,D=x.trustedTypes,z=D?D.createPolicy("lit-html",{createHTML:e=>e}):void 0,C="$lit$",A=`lit$${Math.random().toFixed(9).slice(2)}$`,M="?"+A,S=`<${M}>`,E=document,N=()=>E.createComment(""),T=e=>null===e||"object"!=typeof e&&"function"!=typeof e,I=Array.isArray,O="[ \t\n\f\r]",P=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,L=/-->/g,j=/>/g,U=RegExp(`>|${O}(?:([^\\s"'>=/]+)(${O}*=${O}*(?:[^ \t\n\f\r"'\`<>=]|("|')|))|$)`,"g"),F=/'/g,B=/"/g,R=/^(?:script|style|textarea|title)$/i,H=e=>(t,...n)=>({_$litType$:e,strings:t,values:n}),Z=H(1),W=(H(2),H(3),Symbol.for("lit-noChange")),q=Symbol.for("lit-nothing"),V=new WeakMap,G=E.createTreeWalker(E,129);function Q(e,t){if(!I(e)||!e.hasOwnProperty("raw"))throw Error("invalid template strings array");return void 0!==z?z.createHTML(t):t}const Y=(e,t)=>{const n=e.length-1,a=[];let s,i=2===t?"<svg>":3===t?"<math>":"",r=P;for(let t=0;t<n;t++){const n=e[t];let o,l,c=-1,d=0;for(;d<n.length&&(r.lastIndex=d,l=r.exec(n),null!==l);)d=r.lastIndex,r===P?"!--"===l[1]?r=L:void 0!==l[1]?r=j:void 0!==l[2]?(R.test(l[2])&&(s=RegExp("</"+l[2],"g")),r=U):void 0!==l[3]&&(r=U):r===U?">"===l[0]?(r=s??P,c=-1):void 0===l[1]?c=-2:(c=r.lastIndex-l[2].length,o=l[1],r=void 0===l[3]?U:'"'===l[3]?B:F):r===B||r===F?r=U:r===L||r===j?r=P:(r=U,s=void 0);const u=r===U&&e[t+1].startsWith("/>")?" ":"";i+=r===P?n+S:c>=0?(a.push(o),n.slice(0,c)+C+n.slice(c)+A+u):n+A+(-2===c?t:u)}return[Q(e,i+(e[n]||"<?>")+(2===t?"</svg>":3===t?"</math>":"")),a]};class K{constructor({strings:e,_$litType$:t},n){let a;this.parts=[];let s=0,i=0;const r=e.length-1,o=this.parts,[l,c]=Y(e,t);if(this.el=K.createElement(l,n),G.currentNode=this.el.content,2===t||3===t){const e=this.el.content.firstChild;e.replaceWith(...e.childNodes)}for(;null!==(a=G.nextNode())&&o.length<r;){if(1===a.nodeType){if(a.hasAttributes())for(const e of a.getAttributeNames())if(e.endsWith(C)){const t=c[i++],n=a.getAttribute(e).split(A),r=/([.?@])?(.*)/.exec(t);o.push({type:1,index:s,name:r[2],strings:n,ctor:"."===r[1]?ne:"?"===r[1]?ae:"@"===r[1]?se:te}),a.removeAttribute(e)}else e.startsWith(A)&&(o.push({type:6,index:s}),a.removeAttribute(e));if(R.test(a.tagName)){const e=a.textContent.split(A),t=e.length-1;if(t>0){a.textContent=D?D.emptyScript:"";for(let n=0;n<t;n++)a.append(e[n],N()),G.nextNode(),o.push({type:2,index:++s});a.append(e[t],N())}}}else if(8===a.nodeType)if(a.data===M)o.push({type:2,index:s});else{let e=-1;for(;-1!==(e=a.data.indexOf(A,e+1));)o.push({type:7,index:s}),e+=A.length-1}s++}}static createElement(e,t){const n=E.createElement("template");return n.innerHTML=e,n}}function J(e,t,n=e,a){if(t===W)return t;let s=void 0!==a?n._$Co?.[a]:n._$Cl;const i=T(t)?void 0:t._$litDirective$;return s?.constructor!==i&&(s?._$AO?.(!1),void 0===i?s=void 0:(s=new i(e),s._$AT(e,n,a)),void 0!==a?(n._$Co??=[])[a]=s:n._$Cl=s),void 0!==s&&(t=J(e,s._$AS(e,t.values),s,a)),t}class X{constructor(e,t){this._$AV=[],this._$AN=void 0,this._$AD=e,this._$AM=t}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(e){const{el:{content:t},parts:n}=this._$AD,a=(e?.creationScope??E).importNode(t,!0);G.currentNode=a;let s=G.nextNode(),i=0,r=0,o=n[0];for(;void 0!==o;){if(i===o.index){let t;2===o.type?t=new ee(s,s.nextSibling,this,e):1===o.type?t=new o.ctor(s,o.name,o.strings,this,e):6===o.type&&(t=new ie(s,this,e)),this._$AV.push(t),o=n[++r]}i!==o?.index&&(s=G.nextNode(),i++)}return G.currentNode=E,a}p(e){let t=0;for(const n of this._$AV)void 0!==n&&(void 0!==n.strings?(n._$AI(e,n,t),t+=n.strings.length-2):n._$AI(e[t])),t++}}class ee{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(e,t,n,a){this.type=2,this._$AH=q,this._$AN=void 0,this._$AA=e,this._$AB=t,this._$AM=n,this.options=a,this._$Cv=a?.isConnected??!0}get parentNode(){let e=this._$AA.parentNode;const t=this._$AM;return void 0!==t&&11===e?.nodeType&&(e=t.parentNode),e}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(e,t=this){e=J(this,e,t),T(e)?e===q||null==e||""===e?(this._$AH!==q&&this._$AR(),this._$AH=q):e!==this._$AH&&e!==W&&this._(e):void 0!==e._$litType$?this.$(e):void 0!==e.nodeType?this.T(e):(e=>I(e)||"function"==typeof e?.[Symbol.iterator])(e)?this.k(e):this._(e)}O(e){return this._$AA.parentNode.insertBefore(e,this._$AB)}T(e){this._$AH!==e&&(this._$AR(),this._$AH=this.O(e))}_(e){this._$AH!==q&&T(this._$AH)?this._$AA.nextSibling.data=e:this.T(E.createTextNode(e)),this._$AH=e}$(e){const{values:t,_$litType$:n}=e,a="number"==typeof n?this._$AC(e):(void 0===n.el&&(n.el=K.createElement(Q(n.h,n.h[0]),this.options)),n);if(this._$AH?._$AD===a)this._$AH.p(t);else{const e=new X(a,this),n=e.u(this.options);e.p(t),this.T(n),this._$AH=e}}_$AC(e){let t=V.get(e.strings);return void 0===t&&V.set(e.strings,t=new K(e)),t}k(e){I(this._$AH)||(this._$AH=[],this._$AR());const t=this._$AH;let n,a=0;for(const s of e)a===t.length?t.push(n=new ee(this.O(N()),this.O(N()),this,this.options)):n=t[a],n._$AI(s),a++;a<t.length&&(this._$AR(n&&n._$AB.nextSibling,a),t.length=a)}_$AR(e=this._$AA.nextSibling,t){for(this._$AP?.(!1,!0,t);e!==this._$AB;){const t=k(e).nextSibling;k(e).remove(),e=t}}setConnected(e){void 0===this._$AM&&(this._$Cv=e,this._$AP?.(e))}}class te{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(e,t,n,a,s){this.type=1,this._$AH=q,this._$AN=void 0,this.element=e,this.name=t,this._$AM=a,this.options=s,n.length>2||""!==n[0]||""!==n[1]?(this._$AH=Array(n.length-1).fill(new String),this.strings=n):this._$AH=q}_$AI(e,t=this,n,a){const s=this.strings;let i=!1;if(void 0===s)e=J(this,e,t,0),i=!T(e)||e!==this._$AH&&e!==W,i&&(this._$AH=e);else{const a=e;let r,o;for(e=s[0],r=0;r<s.length-1;r++)o=J(this,a[n+r],t,r),o===W&&(o=this._$AH[r]),i||=!T(o)||o!==this._$AH[r],o===q?e=q:e!==q&&(e+=(o??"")+s[r+1]),this._$AH[r]=o}i&&!a&&this.j(e)}j(e){e===q?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,e??"")}}class ne extends te{constructor(){super(...arguments),this.type=3}j(e){this.element[this.name]=e===q?void 0:e}}class ae extends te{constructor(){super(...arguments),this.type=4}j(e){this.element.toggleAttribute(this.name,!!e&&e!==q)}}class se extends te{constructor(e,t,n,a,s){super(e,t,n,a,s),this.type=5}_$AI(e,t=this){if((e=J(this,e,t,0)??q)===W)return;const n=this._$AH,a=e===q&&n!==q||e.capture!==n.capture||e.once!==n.once||e.passive!==n.passive,s=e!==q&&(n===q||a);a&&this.element.removeEventListener(this.name,this,n),s&&this.element.addEventListener(this.name,this,e),this._$AH=e}handleEvent(e){"function"==typeof this._$AH?this._$AH.call(this.options?.host??this.element,e):this._$AH.handleEvent(e)}}class ie{constructor(e,t,n){this.element=e,this.type=6,this._$AN=void 0,this._$AM=t,this.options=n}get _$AU(){return this._$AM._$AU}_$AI(e){J(this,e)}}const re=x.litHtmlPolyfillSupport;re?.(K,ee),(x.litHtmlVersions??=[]).push("3.3.3");const oe=globalThis;class le extends ${constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){const e=super.createRenderRoot();return this.renderOptions.renderBefore??=e.firstChild,e}update(e){const t=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(e),this._$Do=((e,t,n)=>{const a=n?.renderBefore??t;let s=a._$litPart$;if(void 0===s){const e=n?.renderBefore??null;a._$litPart$=s=new ee(t.insertBefore(N(),e),e,void 0,n??{})}return s._$AI(e),s})(t,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return W}}le._$litElement$=!0,le.finalized=!0,oe.litElementHydrateSupport?.({LitElement:le});const ce=oe.litElementPolyfillSupport;ce?.({LitElement:le}),(oe.litElementVersions??=[]).push("4.2.2");const de={attribute:!0,type:String,converter:w,reflect:!1,hasChanged:b},ue=(e=de,t,n)=>{const{kind:a,metadata:s}=n;let i=globalThis.litPropertyMetadata.get(s);if(void 0===i&&globalThis.litPropertyMetadata.set(s,i=new Map),"setter"===a&&((e=Object.create(e)).wrapped=!0),i.set(n.name,e),"accessor"===a){const{name:a}=n;return{set(n){const s=t.get.call(this);t.set.call(this,n),this.requestUpdate(a,s,e,!0,n)},init(t){return void 0!==t&&this.C(a,void 0,e,t),t}}}if("setter"===a){const{name:a}=n;return function(n){const s=this[a];t.call(this,n),this.requestUpdate(a,s,e,!0,n)}}throw Error("Unsupported decorator location: "+a)};function he(e){return(t,n)=>"object"==typeof n?ue(e,t,n):((e,t,n)=>{const a=t.hasOwnProperty(n);return t.constructor.createProperty(n,e),a?Object.getOwnPropertyDescriptor(t,n):void 0})(e,t,n)}function ge(e){return he({...e,state:!0,attribute:!1})}const pe=i`
.card-margin-top {
  margin-top: 32px;
}
.attributes {
  display: flex;
  white-space: nowrap;
  padding: 8px;
}
.attributes.width-100 {
  padding: 2px;

}
.attribute ha-icon {
  margin-right: 10px;
  margin-left: 5px;
}
.attribute {
  white-space: nowrap;
  display: flex;  
  align-items: center;
  width: 50%;
}
#battery {
  float: right;
  display: flex;
  align-items: center;
  gap: 4px;
  margin-right: 16px;
  margin-top: -15px;
}
.header {
  padding-top: 8px;
  height: 72px;
}
.header-compact {
  padding-top: 4px;
  height: 55px;
}
.attribute .header, .attribute .header-compact {
  height: auto;
  padding-top: 0px;
}
.header > img {
  border-radius: 50%;
  width: 88px;
  height: 88px;
  object-fit: cover;
  margin-left: 16px;
  margin-right: 16px;
  margin-top: -32px;
  float: left;
  box-shadow: var( --ha-card-box-shadow, 0 2px 2px 0 rgba(0, 0, 0, 0.14), 0 1px 5px 0 rgba(0, 0, 0, 0.12), 0 3px 1px -2px rgba(0, 0, 0, 0.2) );
}
.header-compact > img {
  border-radius: 50%;
  width: 50px;
  height: 50px;
  object-fit: cover;
  margin-left: 8px;
  margin-right: 8px;
  margin-top: 0px;
  float: left;
  box-shadow: var( --ha-card-box-shadow, 0 2px 2px 0 rgba(0, 0, 0, 0.14), 0 1px 5px 0 rgba(0, 0, 0, 0.12), 0 3px 1px -2px rgba(0, 0, 0, 0.2) );
}
.header.no-image {
  height: auto;
  padding: 16px;
}
.header.no-image + .divider {
  margin-top: 0;
}
.header-compact.no-image {
  height: auto;
  padding: 8px 16px;
}
.header.no-image > #name,
.header-compact.no-image > #name {
  margin-top: 0;
  margin-left: 0;
}
.header > #name {
  font-weight: bold;
  width: 100%;
  margin-top: 16px;
  display: block;
}
.header-compact > #name {
  font-weight: bold;
  width: 100%;
  margin-top: 8px;
  display: block;
  white-space: nowrap;
}
#name ha-icon {
    color: var(--error-color, #db4437);
}
.header > #species {
  color: var(--secondary-text-color);
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.header-compact > #species {
  line-height: 85%;
  color: var(--secondary-text-color);
  font-size: 0.8em;
  margin-top: 0px;
  margin-right: 4px;
  opacity: 0.4;
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.meter {
  height: 8px;
  background-color: var(--primary-background-color);
  border-radius: 2px;
  display: inline-grid;
  overflow: hidden;
}
.meter.red {
  flex-grow: 1;
  margin-right: 5px;
  max-width: 5%
}
.meter-wrap {
  flex-grow: 10;
  margin-right: 5px;
  max-width: 40%;
  position: relative;
  display: inline-grid;
}
.attribute.tooltip.width-100 .meter-wrap {
  max-width: 90%;
}
.attribute.tooltip.width-100.has-units .meter-wrap {
  max-width: 70%;
}
.attribute.has-limits {
  padding-bottom: 12px;
}
.meter-wrap > .limits {
  position: absolute;
  top: 100%;
  left: 0;
  right: 0;
  display: flex;
  justify-content: space-between;
  /* A short bar is narrower than its two labels; keep them apart. */
  gap: 0.6em;
  white-space: nowrap;
  font-size: 0.7em;
  line-height: 1.4;
  color: var(--secondary-text-color);
}
.meter > span {
  grid-row: 1;
  grid-column: 1;
  height: 100%;
}
.meter > .good {
  background-color: var(--success-color, #43a047);
}
.meter > .bad {
  background-color: var(--error-color, #db4437);
}
.meter > .unavailable {
  background-color: rgba(158,158,158,1);
}
.divider {
  height: 1px;
  background-color: #727272;
  opacity: 0.25;
  margin-left: 8px;
  margin-right: 8px;
}
.tooltip {
  position: relative;
}
.tooltip .tip {
  display: none;
  opacity: 0;
  visibility: hidden;
  position: absolute;
  padding: 6px 10px;
  top: 3.3em;
  left: 50%;
  -webkit-transform: translateX(-50%) translateY(-180%);
          transform: translateX(-50%) translateY(-180%);
  background: grey;
  color: white;
  white-space: nowrap;
  z-index: 2;
  border-radius: 2px;
  transition: opacity 0.2s cubic-bezier(0.64, 0.09, 0.08, 1), -webkit-transform 0.2s cubic-bezier(0.64, 0.09, 0.08, 1);
  transition: opacity 0.2s cubic-bezier(0.64, 0.09, 0.08, 1), transform 0.2s cubic-bezier(0.64, 0.09, 0.08, 1);
  transition: opacity 0.2s cubic-bezier(0.64, 0.09, 0.08, 1), transform 0.2s cubic-bezier(0.64, 0.09, 0.08, 1), -webkit-transform 0.2s cubic-bezier(0.64, 0.09, 0.08, 1);
}
.battery.tooltip .tip {
  top: 2em;
}
.extra-badge {
  display: inline-block;
  margin-right: 8px;
  cursor: pointer;
}
.extra-badge .badge-text {
  font-size: 0.9em;
  margin-left: 2px;
  vertical-align: middle;
}
.extra-badge.tooltip .tip {
  top: 2em;
}
.tooltip:hover .tip, .tooltip:active .tip {
  display: block;
  opacity: 1;
  visibility: visible;
  -webkit-transform: translateX(-50%) translateY(-200%);
          transform: translateX(-50%) translateY(-200%);
}
.width-100 {
  width: 100%;
  margin-bottom: 3px;
  margin-right: 5px;
}
@media (max-width: 600px) {
  .header > .unit {
    display: none;
  }
}
.care-info {
  padding: 8px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.care-item {
  display: flex;
  flex-direction: column;
}
.care-heading {
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 500;
  margin-bottom: 2px;
}
.care-heading ha-icon {
  color: var(--secondary-text-color);
}
.care-text {
  white-space: normal;
  overflow-wrap: break-word;
  line-height: 1.4;
  color: var(--secondary-text-color);
}
.care-info--dialog {
  padding: 4px 4px 8px;
}
.care-info-empty {
  padding: 8px 4px;
  color: var(--secondary-text-color);
}
.has-lightbox {
  cursor: pointer;
}
.image-dialog {
  display: flex;
  flex-direction: column;
  align-items: center;
}
.image-dialog img {
  max-width: 100%;
  max-height: 80vh;
  object-fit: contain;
}
`,_e=i`
.care-confirm-actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}
.care-row-actions {
  display: flex;
  align-items: center;
  gap: 4px;
  flex: none;
}
.care-icon-button {
  background: none;
  border: none;
  padding: 4px;
  cursor: pointer;
  color: var(--secondary-text-color);
}
.care-snooze-menu {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 4px;
  margin-top: 4px;
}
.care-snooze-date {
  display: flex;
  align-items: center;
  gap: 4px;
  margin: 0;
}
.care-done-on {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 12px;
}
.care-snooze-date input,
.care-done-on input {
  font: inherit;
  font-size: 0.9em;
  padding: 2px 6px;
  color: var(--primary-text-color);
  background: var(--card-background-color);
  border: 1px solid var(--divider-color);
  border-radius: 8px;
}
`,me=i`
.next-care {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 16px;
  padding: 0 8px 8px;
}
.next-care-item {
  display: flex;
  align-items: center;
  gap: 6px;
  color: var(--secondary-text-color);
}
.next-care-item ha-icon {
  --mdc-icon-size: 20px;
  margin-left: 5px;
}
.next-care-item.alert {
  color: var(--error-color, #db4437);
}
.next-care-item.alert.warning {
  color: var(--warning-color, #ffa600);
}
`,fe=i`
:host {
  display: block;
}
.care-body {
  container-type: inline-size;
}
.care-rows {
  display: grid;
  grid-template-columns: 1fr;
  padding: 4px 8px 8px;
}
@container (min-width: 460px) {
  .care-rows {
    grid-template-columns: 1fr 1fr;
    column-gap: 28px;
  }
  /* Keeps Light | Soil paired when Prune or Light is hidden */
  .care-row-light {
    grid-column: 1;
  }
  .care-row-soil {
    grid-column: 2;
  }
}
.care-row {
  padding: 8px 4px;
  border-bottom: 1px solid var(--divider-color, rgba(114, 114, 114, 0.25));
}
.care-row-head {
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 36px;
}
.care-row-toggle {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 1;
  min-width: 0;
  cursor: pointer;
}
.care-row-head ha-icon {
  color: var(--secondary-text-color);
  flex: none;
}
.care-row-title {
  font-weight: 500;
  flex: none;
}
.care-row-status {
  color: var(--secondary-text-color);
  flex: 1;
  min-width: 0;
}
.care-row.alert {
  background: rgba(var(--rgb-error-color, 219, 68, 55), 0.12);
  border-bottom-color: transparent;
  border-radius: 6px;
  padding: 8px;
  margin: 2px 0;
}
/* Folded rows sit as tight as the flower card's bars, so the two cards line up */
.care-row.folded {
  padding: 3px 4px;
}
.care-row.folded .care-row-head {
  min-height: 28px;
}
.care-row.alert.folded {
  padding: 3px 8px;
  margin: 1px 0;
}
.care-row.alert .care-row-head ha-icon,
.care-row.alert .care-row-title,
.care-row.alert .care-row-status {
  color: var(--error-color, #db4437);
}
.care-row.alert.warning {
  background: rgba(var(--rgb-warning-color, 255, 166, 0), 0.12);
}
.care-row.alert.warning .care-row-head ha-icon,
.care-row.alert.warning .care-row-title,
.care-row.alert.warning .care-row-status {
  color: var(--warning-color, #ffa600);
}
.care-row-sub {
  color: var(--secondary-text-color);
  font-size: 0.9em;
  margin: 2px 0 0 32px;
}
.care-row .care-text {
  margin: 4px 0 0 32px;
}
.care-progress {
  height: 4px;
  margin: 4px 0 0 32px;
  border-radius: 2px;
  background-color: var(--divider-color, rgba(114, 114, 114, 0.25));
  overflow: hidden;
}
.care-progress > div {
  height: 100%;
  background-color: var(--primary-color);
}
.care-progress > div.moisture {
  background-color: var(--info-color, #039be5);
}
.care-progress > div.overdue {
  background-color: var(--error-color, #db4437);
}
.care-hint {
  grid-column: 1 / -1;
  padding: 8px 4px;
  color: var(--secondary-text-color);
}
.care-all-good {
  grid-column: 1 / -1;
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 4px 4px 0;
  color: var(--secondary-text-color);
}
.care-all-good ha-icon {
  --mdc-icon-size: 18px;
  color: var(--success-color, #43a047);
}
`,ye=["water","fertilize","repot","prune"];function we(e){return ye.includes(e)}const be=[{value:"care_watering",row:"water"},{value:"care_fertilization",row:"fertilize"},{value:"care_repotting",row:"repot"},{value:"care_pruning",row:"prune"},{value:"care_sunlight",row:"light"},{value:"care_soil",row:"soil"}];function ve(e){const t=be.find(t=>t.row===e);if(void 0===t)throw new Error(`No show_care value selects the ${e} row`);return t.value}const $e={water:"care_watering",fertilize:"care_fertilization",repot:null,prune:"care_pruning",light:"care_sunlight",soil:"care_soil"},xe={moisture:"water",conductivity:"fertilize",illuminance:"light",dli:"light"},ke={water:"moisture",fertilize:"conductivity"},De=/^\d{4}-\d{2}-\d{2}$/,ze=864e5,Ce=new Map;function Ae(e,t){const n={};for(const a of function(e){let t=Ce.get(e);return void 0===t&&(t=new Intl.DateTimeFormat("en-US",{timeZone:e,hourCycle:"h23",year:"numeric",month:"numeric",day:"numeric",hour:"numeric",minute:"numeric",second:"numeric"}),Ce.set(e,t)),t}(t).formatToParts(e))"literal"!==a.type&&(n[a.type]=Number(a.value));return{year:n.year,month:n.month,day:n.day,hour:n.hour,minute:n.minute,second:n.second}}function Me(e,t){if(De.test(e)){const[t,n,a]=e.split("-").map(Number);return{year:t,month:n,day:a}}const n=new Date(e);if(isNaN(n.getTime()))throw new Error(`Invalid date: ${e}`);return Ae(n,t)}function Se(e){return De.test(e)||!isNaN(new Date(e).getTime())}function Ee(e){const t={...e};return void 0===t.due||Se(t.due)||(console.warn(`Ignoring unparsable due date on to-do item ${e.uid}: ${e.due}`),delete t.due),void 0===t.completed||Se(t.completed)||(console.warn(`Ignoring unparsable completed date on to-do item ${e.uid}: ${e.completed}`),delete t.completed),t}function Ne(e){return Math.round(Date.UTC(e.year,e.month-1,e.day)/ze)}function Te(e){return Ae(e.now,e.timeZone)}function Ie(e,t){return Ne(Me(e,t))}function Oe(e){return new Date(e*ze).toISOString().slice(0,10)}function Pe(e,t){const n=Ae(e,t);return Date.UTC(n.year,n.month-1,n.day,n.hour,n.minute,n.second)-1e3*Math.floor(e.getTime()/1e3)}function Le(e,t,n){if(!e.description)return null;const a=e.description.split("\n").map(e=>e.trim());for(const e of ye)if(a.includes(`${t}${n}${e}`))return e;return null}function je(e,t){return Ie(e,t.timeZone)-Ne(Te(t))}function Ue(e,t,n){if(null===e||null===t)return null;const a=Ie(e,n.timeZone),s=Ie(t,n.timeZone),i=Ne(Te(n));return i>=s||s<=a?1:Math.max(0,(i-a)/(s-a))}function Fe(e,t){const n=Date.UTC(e.year,e.month-1,e.day,e.hour,e.minute,e.second),a=n-Pe(new Date(n),t);return new Date(n-Pe(new Date(a),t))}function Be(e,t,n){if(!De.test(t))throw new Error(`Not a date: ${t}`);if(null===e||De.test(e))return{due_date:t};const[a,s,i]=t.split("-").map(Number);return{due_datetime:Fe({...Ae(new Date(e),n.timeZone),year:a,month:s,day:i},n.timeZone).toISOString()}}function Re(e){return null===e.snooze||null===e.intervalDays||e.intervalDays<=0?null:e.intervalDays}function He(e,t,n){const a=Me(e,n);return new Date(a.year,a.month-1,a.day).toLocaleDateString(t,{day:"numeric",month:"short"})}function Ze(e,t){return Math.max(0,je(e,t))}function We(e,t){if(null===t)return null;const n=e[t]?.state;return void 0!==n&&Se(n)?n:null}function qe(e,t){const n={lastDone:{},nextWatering:null};if(null===e)return n;for(const a of ye){const s=We(t,e.events[a]);null!==s&&(n.lastDone[a]=s)}return n.nextWatering=We(t,e.next_watering),n}const Ve=be.map(e=>e.row);function Ge(e,t=Ve){const n=t.map(ve).join(", ");if(null==e||Array.isArray(e)&&0===e.length)return new Set(t);if(!Array.isArray(e))throw new Error(`show_care must be a list of: ${n}`);const a=new Set;for(const s of e){const e=be.find(e=>e.value===s);if(void 0===e||!t.includes(e.row))throw new Error(`Unknown show_care value "${s}". Valid values: ${n}`);a.add(e.row)}return a}function Qe(e){return"compact"===e?"compact":"full"}function Ye(e,t){const n=$e[e];if(null===n)return[];const a=t[n];return"string"==typeof a&&""!==a.trim()?[a]:[]}function Ke(e){let t=null;for(const n of e)n.completed&&(null===t||new Date(n.completed).getTime()>new Date(t).getTime())&&(t=n.completed);return t}function Je(e,t){const n=je(e,t);return n<0?{kind:"overdue",days:-n}:0===n?{kind:"due_today"}:{kind:"due",days:n,date:De.test(e)?e:Oe(Ie(e,t.timeZone))}}function Xe(e){return"overdue"===e.kind||"due_today"===e.kind?"error":"snoozed"===e.kind||"awaiting_sensor"===e.kind?"warning":null}function et(e){return null===e.alert?"":`alert ${e.alert}`}function tt(e){return{uid:e.uid,due:e.due??null}}function nt(e,t){return je(e,t)<=2}function at(e,t){let n=null;for(const a of e){const e=a.due??Oe(Ne(Te(t)));(null===n||Ie(e,t.timeZone)<Ie(n,t.timeZone))&&(n=e)}return n}function st(e){if("number"!=typeof e&&"string"!=typeof e)return null;if("string"==typeof e&&""===e.trim())return null;const t=Number(e);return Number.isFinite(t)?t:null}function it(e){if("object"!=typeof e||null===e)return null;const t=e,n=st(t.current),a=st(t.min),s=st(t.max);return null===n||null===a||null===s?null:{current:n,min:a,max:s,unit:"string"==typeof t.unit_of_measurement?t.unit_of_measurement:""}}function rt(e,t){const n=ke[e];if(void 0===n)return null;const a=t[n];if(void 0===a)return null;let s=null;if(a.max>a.min){const e=(a.current-a.min)/(a.max-a.min);s=Math.min(1,Math.max(0,e))}return{value:a.current,min:a.min,unit:a.unit,barFraction:s}}function ot(e){return null===e.due||Se(e.due)?e:(console.warn(`Ignoring unparsable due date on to-do item ${e.uid}: ${e.due}`),{uid:e.uid,due:null})}function lt(e,t){const n=t.care;return null===n?{openItems:[],lastDone:null}:function(e,t){return void 0===t.open_items||void 0===t.last_done?null:{openItems:(t.open_items[e]??[]).map(ot),lastDone:t.last_done[e]}}(e,n)??function(e,t,n){const a=null===n.todo_list?[]:t.items.filter(a=>Le(a,t.plantEntityId,n.marker_separator)===e).map(Ee),s=a.filter(e=>"needs_action"===e.status).map(tt),i=a.filter(e=>"completed"===e.status);return{openItems:s,lastDone:t.lastDone[e]??Ke(i)}}(e,t,n)}function ct(e,t,n,a){const s=t.care,i=null!==s&&null!==s.todo_list,r=null===s?"none":s.modes[e],{openItems:o,lastDone:l}=lt(e,t),c=at(o,a),d=n.get(e),u="Low"===d,h="High"===d;let g={kind:"none"};null!==c?(g=Je(c,a),"due"===g.kind&&u&&(g={kind:"snoozed",days:g.days,date:g.date})):u?g=function(e,t,n){const a=lt(e,t).lastDone;if(null===a)return{kind:"due_today"};const s=Ie(a,n.timeZone),i={kind:"awaiting_sensor",date:Oe(s)};let r=s;if("fertilize"===e){const e=lt("water",t).lastDone,a=null===e?null:Ie(e,n.timeZone);if(null===a||a<s)return i;r=a}return Ne(Te(n))-r>1?{kind:"due_today"}:i}(e,t,a):"water"===e&&null!==t.nextWatering&&(g={kind:"prediction",at:t.nextWatering});const p="overdue"===g.kind||"due_today"===g.kind,_=o.length>0,m=o.map(e=>e.uid);let f=null;i&&_&&"interval"===r?f={uids:m,emphasis:p?"solid":"outlined",sensor:!1}:i&&_&&"sensor"===r&&(f={uids:m,emphasis:"outlined",sensor:!0});let y=null;return i&&null!==c&&nt(c,a)&&(y={items:o,due:c}),{row:{key:e,alert:Xe(g)??(h?"error":null),status:g,lastDone:l,intervalDays:null!==s&&"interval"===r?s.intervals[e]:null,texts:Ye(e,t.attributes),done:f,snooze:y,progress:"interval"===r?Ue(l,c,a):null,reading:rt(e,t.readings)},hasOpenItems:_}}function dt(e,t,n){return{key:e,alert:"light"===e&&n.has("light")?"error":null,status:{kind:"none"},lastDone:null,intervalDays:null,texts:Ye(e,t.attributes),done:null,snooze:null,progress:null,reading:null}}function ut(e,t,n){return e.texts.length>0||n||"interval"===t||null!==e.lastDone}function ht(e,t){const n=function(e){const t=new Map,n=e.problems;if(!Array.isArray(n))return t;for(const e of n){const n=xe[e.sensor_type??""];if(!n)continue;const a="High"===e.status?"High":"Low";"Low"!==t.get(n)&&t.set(n,a)}return t}(e.attributes),a=[];for(const s of ye){const{row:i,hasOpenItems:r}=ct(s,e,n,t);("prune"!==s||ut(i,null===e.care?"none":e.care.modes.prune,r))&&a.push(i)}const s=dt("light",e,n);(s.texts.length>0||null!==s.alert)&&a.push(s);const i=dt("soil",e,n);return i.texts.length>0&&a.push(i),a}function gt(e,t){switch(e.status.kind){case"overdue":return-e.status.days;case"due_today":return 0;case"due":case"snoozed":return e.status.days;case"prediction":return Ze(e.status.at,t);case"awaiting_sensor":case"none":return null}}const pt="task:";function _t(e){return e.startsWith(pt)}function mt(e,t){if(!e.description||""===t)return null;let n=null;const a=[];for(const s of e.description.split("\n")){const e=s.trim(),i=e.indexOf(t);if(i<=0)continue;const r=e.slice(0,i),o=e.slice(i+t.length);if(!r.startsWith("plant.")||!o.startsWith(pt)||o===pt)continue;const l=o.slice(5);null===n&&(n=l),l!==n||a.includes(r)||a.push(r)}return null===n?null:{slug:n,plants:a}}function ft(e,t){return(e.find(e=>e.due===t)??e[0]).summary}function yt(e,t){const n=[];for(const a of function(e){const t=e.care;if(null===t||null===t.todo_list)return[];const n=new Map;for(const a of e.items){const s=mt(a,t.marker_separator);if(null===s||!s.plants.includes(e.plantEntityId))continue;const i=Ee(a),r=n.get(s.slug)??{slug:s.slug,open:[],completed:[],plants:[]};if("needs_action"===i.status){r.open.push(i);for(const e of s.plants)r.plants.includes(e)||r.plants.push(e)}else r.completed.push(i);n.set(s.slug,r)}return[...n.values()].filter(e=>e.open.length>0)}(e)){const e=a.open.map(tt),s=at(e,t),i=Je(s,t),r="overdue"===i.kind||"due_today"===i.kind,o=a.open.map(e=>e.uid);n.push({key:`${pt}${a.slug}`,alert:Xe(i),status:i,lastDone:Ke(a.completed),intervalDays:null,texts:[],done:{uids:o,emphasis:r?"solid":"outlined",sensor:!1},snooze:nt(s,t)?{items:e,due:s}:null,progress:null,reading:null,task:{slug:a.slug,summary:ft(a.open,s),plants:a.plants}})}return n.sort((e,n)=>(gt(e,t)??0)-(gt(n,t)??0))}function wt(e,t,n){const a=Le(e,t,n);if(null!==a)return a;const s=mt(e,n);return null!==s&&s.plants.includes(t)?`${pt}${s.slug}`:null}function bt(e,t){const n=e.care;if(null===n)return[];const a=Ne(Te(t)),s=n.last_done,i=void 0===s?[]:function(e,t,n,a){const s=[];for(const i of ye){const r=t[i];null!==r&&Ie(r,a)===n&&s.push({id:`${e}|${i}`,key:i,summary:null})}return s}(e.plantEntityId,s,a,t.timeZone);if(null===n.todo_list)return i;for(const r of e.items){if("completed"!==r.status)continue;const o=Ee(r);if(void 0===o.completed||Ie(o.completed,t.timeZone)!==a)continue;const l=wt(o,e.plantEntityId,n.marker_separator);null===l||void 0!==s&&we(l)||i.push({id:o.uid,key:l,summary:_t(l)?o.summary:null})}return i}const vt={en:JSON.parse('{"moisture":"Soil moisture","conductivity":"Conductivity","temperature":"Temperature","illuminance":"Illuminance","humidity":"Air humidity","dli":"Daily light integral","dli_24h":"DLI (24h rolling)","co2":"CO2","soil_temperature":"Soil temperature","vpd":"Vapour pressure deficit","care":"Care","care_watering":"Watering","care_sunlight":"Sunlight","care_soil":"Soil","care_pruning":"Pruning","care_repotting":"Repotting","care_fertilization":"Fertilization","no_care_info":"No care information available.","card_name":"Flower card","settings_bars":"Bars","settings_care_info":"Care Info","settings_appearance":"Appearance","settings_display_type":"Display Type","settings_battery_sensor":"Battery Sensor","settings_battery_warn_level":"Battery critical below","settings_battery_ok_level":"Battery OK from","settings_show_bars":"Show Bars","settings_show_care_info":"Show Care Info","settings_show_next_care":"Show next care tasks","settings_hide_species":"Hide Species","settings_hide_image":"Hide Image","settings_hide_units":"Hide Units","settings_show_limits":"Show Min/Max Values","settings_full":"Full","settings_compact":"Compact","settings_folded":"Folded","care_row_water":"Water","care_row_fertilize":"Fertilize","care_row_repot":"Repot","care_row_prune":"Prune","care_row_light":"Light","care_row_soil":"Soil","care_status_prediction":"~{n} days at this rate ({date})","care_status_prediction_today":"dry today at this rate","care_status_prediction_one":"~1 day at this rate ({date})","care_status_due":"due in {n} days ({date})","care_status_due_tomorrow":"due tomorrow ({date})","care_status_due_today":"due today","care_status_snoozed":"snoozed until {date}","care_status_awaiting_sensor":"done {date} · waiting for the sensor","care_status_overdue":"{n} days late","care_status_overdue_one":"1 day late","care_last":"Last {date}","care_not_recorded":"Not recorded yet","care_every":"every {n} days","care_done":"Done","care_no_list":"Choose a to-do list under Configure → Care tasks to track care.","care_error":"Could not read care data from Plant Monitor.","care_needs_plant":"Update the Plant integration to see care tasks.","care_card_name":"Flower care card","care_confirm_early":"Not due until {date}. Mark as done now?","care_confirm_sensor_water":"The sensor has not seen a watering. Mark as done anyway?","care_confirm_sensor_fertilize":"The sensor has not seen a fertilizing. Mark as done anyway?","care_confirm_done":"Mark as done","care_done_on":"Done on","care_cancel":"Cancel","care_snooze":"Snooze","care_snooze_1d":"1 day","care_snooze_3d":"3 days","care_snooze_1w":"1 week","care_snooze_pick":"Pick a date…","care_snooze_set":"Set","care_skip":"Skip","care_skip_hint":"Plan the next one {n} days after this due date","care_all_good":"All good, nothing to do right now","care_reading_moisture":"Moisture {value} {unit}","care_reading_conductivity":"Conductivity {value} {unit}","care_reading_min":"min {min}","agenda_card_name":"Flower care agenda","agenda_title_default":"Plants","agenda_group_today":"Today","agenda_group_tomorrow":"Tomorrow","agenda_group_week":"This week","agenda_no_area":"No area","agenda_summary":"{n} to do","agenda_summary_overdue":"{n} overdue","agenda_water_all":"Water all {n}","agenda_later":"{n} more later","agenda_completed_today":"Completed today ({n})","agenda_show":"show","agenda_hide":"hide","agenda_empty":"Nothing to do the next {n} days","agenda_sensor":"sensor","settings_scope":"Plants","settings_area":"Area","settings_floor":"Floor","settings_label":"Label","settings_exclude_label":"Leave out plants with label","settings_group_by":"Group by","settings_group_by_due":"Due date","settings_group_by_area":"Area","settings_days":"Days ahead","settings_show_predictions":"Show predicted watering","settings_show_filters":"Show filter chips","settings_show_tasks":"Show extra tasks","agenda_tasks":"Tasks"}'),de:JSON.parse('{"moisture":"Bodenfeuchtigkeit","conductivity":"Leitfähigkeit","temperature":"Temperatur","illuminance":"Beleuchtungsstärke","humidity":"Luftfeuchtigkeit","dli":"Tägliches Lichtintegral","dli_24h":"DLI (24h rollierend)","co2":"CO2","soil_temperature":"Bodentemperatur","vpd":"Dampfdruckdefizit","care":"Pflege","care_watering":"Bewässerung","care_sunlight":"Sonnenlicht","care_soil":"Erde","care_pruning":"Rückschnitt","care_repotting":"Umtopfen","care_fertilization":"Düngung","no_care_info":"Keine Pflegeinformationen verfügbar.","card_name":"Flower-Karte","settings_bars":"Balken","settings_care_info":"Pflegeinfo","settings_appearance":"Darstellung","settings_display_type":"Darstellungstyp","settings_battery_sensor":"Batteriesensor","settings_battery_warn_level":"Batterie kritisch unter","settings_battery_ok_level":"Batterie OK ab","settings_show_bars":"Balken anzeigen","settings_show_care_info":"Pflegeinfos anzeigen","settings_show_next_care":"Nächste Pflegeaufgaben anzeigen","settings_hide_species":"Spezies ausblenden","settings_hide_image":"Bild ausblenden","settings_hide_units":"Einheiten ausblenden","settings_show_limits":"Min/Max-Werte anzeigen","settings_full":"Voll","settings_compact":"Kompakt","settings_folded":"Eingeklappt","care_row_water":"Gießen","care_row_fertilize":"Düngen","care_row_repot":"Umtopfen","care_row_prune":"Schneiden","care_row_light":"Licht","care_row_soil":"Erde","care_status_prediction":"~{n} Tage bei diesem Tempo ({date})","care_status_prediction_today":"heute trocken bei diesem Tempo","care_status_prediction_one":"~1 Tag bei diesem Tempo ({date})","care_status_due":"fällig in {n} Tagen ({date})","care_status_due_tomorrow":"morgen fällig ({date})","care_status_due_today":"heute fällig","care_status_snoozed":"zurückgestellt bis {date}","care_status_awaiting_sensor":"erledigt am {date} · wartet auf den Sensor","care_status_overdue":"{n} Tage überfällig","care_status_overdue_one":"1 Tag überfällig","care_last":"Zuletzt {date}","care_not_recorded":"Noch nicht erfasst","care_every":"alle {n} Tage","care_done":"Erledigt","care_no_list":"Wähle unter Konfigurieren → Pflegeaufgaben eine To-do-Liste, um die Pflege zu verfolgen.","care_error":"Pflegedaten konnten nicht von Plant Monitor gelesen werden.","care_needs_plant":"Aktualisiere die Plant-Integration, um Pflegeaufgaben zu sehen.","care_card_name":"Flower-Care-Karte","care_confirm_early":"Erst am {date} fällig. Jetzt als erledigt markieren?","care_confirm_sensor_water":"Der Sensor hat kein Gießen erkannt. Trotzdem als erledigt markieren?","care_confirm_sensor_fertilize":"Der Sensor hat kein Düngen erkannt. Trotzdem als erledigt markieren?","care_confirm_done":"Als erledigt markieren","care_done_on":"Erledigt am","care_cancel":"Abbrechen","care_snooze":"Verschieben","care_snooze_1d":"1 Tag","care_snooze_3d":"3 Tage","care_snooze_1w":"1 Woche","care_snooze_pick":"Datum wählen…","care_snooze_set":"Festlegen","care_skip":"Überspringen","care_skip_hint":"Die nächste {n} Tage nach diesem Fälligkeitsdatum planen","care_all_good":"Alles in Ordnung, gerade nichts zu tun","care_reading_moisture":"Bodenfeuchtigkeit {value} {unit}","care_reading_conductivity":"Leitfähigkeit {value} {unit}","care_reading_min":"min. {min}","agenda_card_name":"Flower-Care-Agenda","agenda_title_default":"Pflanzen","agenda_group_today":"Heute","agenda_group_tomorrow":"Morgen","agenda_group_week":"Diese Woche","agenda_no_area":"Kein Bereich","agenda_summary":"{n} zu tun","agenda_summary_overdue":"{n} überfällig","agenda_water_all":"Alle {n} gießen","agenda_later":"{n} weitere später","agenda_completed_today":"Heute erledigt ({n})","agenda_show":"anzeigen","agenda_hide":"ausblenden","agenda_empty":"Nichts zu tun in den nächsten {n} Tagen","agenda_sensor":"Sensor","settings_scope":"Pflanzen","settings_area":"Bereich","settings_floor":"Etage","settings_label":"Label","settings_exclude_label":"Pflanzen mit Label ausblenden","settings_group_by":"Gruppieren nach","settings_group_by_due":"Fälligkeit","settings_group_by_area":"Bereich","settings_days":"Tage voraus","settings_show_predictions":"Vorhergesagtes Gießen anzeigen","settings_show_filters":"Filter-Chips anzeigen","settings_show_tasks":"Zusätzliche Aufgaben anzeigen","agenda_tasks":"Aufgaben"}'),nl:JSON.parse('{"moisture":"Bodemvochtigheid","conductivity":"Geleidbaarheid","temperature":"Temperatuur","illuminance":"Verlichtingssterkte","humidity":"Luchtvochtigheid","dli":"Dagelijkse lichtintegraal","dli_24h":"DLI (24u voortschrijdend)","co2":"CO2","soil_temperature":"Bodemtemperatuur","vpd":"Dampdrukdeficit","care":"Verzorging","care_watering":"Water geven","care_sunlight":"Zonlicht","care_soil":"Grond","care_pruning":"Snoeien","care_repotting":"Verpotten","care_fertilization":"Bemesting","no_care_info":"Geen verzorgingsinformatie beschikbaar.","card_name":"Flower-kaart","settings_bars":"Balken","settings_care_info":"Verzorgingsinfo","settings_appearance":"Weergave","settings_display_type":"Weergavetype","settings_battery_sensor":"Batterijsensor","settings_battery_warn_level":"Batterij kritiek onder","settings_battery_ok_level":"Batterij OK vanaf","settings_show_bars":"Balken tonen","settings_show_care_info":"Verzorgingsinfo tonen","settings_show_next_care":"Volgende verzorgingstaken tonen","settings_hide_species":"Soortnaam verbergen","settings_hide_image":"Afbeelding verbergen","settings_hide_units":"Eenheden verbergen","settings_show_limits":"Min/Max-waarden tonen","settings_full":"Volledig","settings_compact":"Compact","settings_folded":"Ingeklapt","care_row_water":"Water geven","care_row_fertilize":"Bemesten","care_row_repot":"Verpotten","care_row_prune":"Snoeien","care_row_light":"Licht","care_row_soil":"Grond","care_status_prediction":"~{n} dagen in dit tempo ({date})","care_status_prediction_today":"vandaag droog in dit tempo","care_status_prediction_one":"~1 dag in dit tempo ({date})","care_status_due":"over {n} dagen ({date})","care_status_due_tomorrow":"morgen ({date})","care_status_due_today":"vandaag","care_status_snoozed":"uitgesteld tot {date}","care_status_awaiting_sensor":"gedaan op {date} · wacht op de sensor","care_status_overdue":"{n} dagen te laat","care_status_overdue_one":"1 dag te laat","care_last":"Laatst {date}","care_not_recorded":"Nog niet geregistreerd","care_every":"elke {n} dagen","care_done":"Gedaan","care_no_list":"Kies een takenlijst onder Configureren → Verzorgingstaken om de verzorging bij te houden.","care_error":"Kon de verzorgingsgegevens niet van Plant Monitor lezen.","care_needs_plant":"Werk de Plant-integratie bij om verzorgingstaken te zien.","care_card_name":"Flower-care-kaart","care_confirm_early":"Pas op {date} aan de beurt. Nu als gedaan markeren?","care_confirm_sensor_water":"De sensor heeft geen watergift gezien. Toch als gedaan markeren?","care_confirm_sensor_fertilize":"De sensor heeft geen bemesting gezien. Toch als gedaan markeren?","care_confirm_done":"Markeren als gedaan","care_done_on":"Gedaan op","care_cancel":"Annuleren","care_snooze":"Uitstellen","care_snooze_1d":"1 dag","care_snooze_3d":"3 dagen","care_snooze_1w":"1 week","care_snooze_pick":"Kies een datum…","care_snooze_set":"Instellen","care_skip":"Overslaan","care_skip_hint":"De volgende {n} dagen na deze vervaldatum plannen","care_all_good":"Alles in orde, nu niets te doen","care_reading_moisture":"Bodemvochtigheid {value} {unit}","care_reading_conductivity":"Geleidbaarheid {value} {unit}","care_reading_min":"min. {min}","agenda_card_name":"Flower-care-agenda","agenda_title_default":"Planten","agenda_group_today":"Vandaag","agenda_group_tomorrow":"Morgen","agenda_group_week":"Deze week","agenda_no_area":"Geen ruimte","agenda_summary":"{n} te doen","agenda_summary_overdue":"{n} achterstallig","agenda_water_all":"Alle {n} water geven","agenda_later":"nog {n} later","agenda_completed_today":"Vandaag gedaan ({n})","agenda_show":"tonen","agenda_hide":"verbergen","agenda_empty":"Niets te doen de komende {n} dagen","agenda_sensor":"sensor","settings_scope":"Planten","settings_area":"Ruimte","settings_floor":"Verdieping","settings_label":"Label","settings_exclude_label":"Planten met label weglaten","settings_group_by":"Groeperen op","settings_group_by_due":"Vervaldatum","settings_group_by_area":"Ruimte","settings_days":"Dagen vooruit","settings_show_predictions":"Voorspelde watergift tonen","settings_show_filters":"Filterchips tonen","settings_show_tasks":"Extra taken tonen","agenda_tasks":"Taken"}'),ar:JSON.parse('{"moisture":"رطوبة التربة","conductivity":"الموصلية","temperature":"درجة الحرارة","illuminance":"شدة الإضاءة","humidity":"رطوبة الهواء","dli":"تكامل الضوء اليومي","dli_24h":"DLI (آخر 24 ساعة)","co2":"CO2","soil_temperature":"درجة حرارة التربة","vpd":"عجز ضغط البخار","care":"العناية","care_watering":"الري","care_sunlight":"ضوء الشمس","care_soil":"التربة","care_pruning":"التقليم","care_repotting":"إعادة الزراعة في أصيص","care_fertilization":"التسميد","no_care_info":"لا تتوفر معلومات عن العناية.","card_name":"بطاقة النبات","settings_bars":"الأشرطة","settings_care_info":"معلومات العناية","settings_appearance":"المظهر","settings_display_type":"نوع العرض","settings_battery_sensor":"مستشعر البطارية","settings_battery_warn_level":"البطارية حرجة تحت","settings_battery_ok_level":"البطارية جيدة من","settings_show_bars":"إظهار الأشرطة","settings_show_care_info":"إظهار معلومات العناية","settings_show_next_care":"إظهار مهام العناية التالية","settings_hide_species":"إخفاء النوع","settings_hide_image":"إخفاء الصورة","settings_hide_units":"إخفاء الوحدات","settings_show_limits":"إظهار القيم الدنيا والقصوى","settings_full":"كامل","settings_compact":"مضغوط","settings_folded":"مطوي","care_row_water":"الري","care_row_fertilize":"التسميد","care_row_repot":"إعادة الزراعة","care_row_prune":"التقليم","care_row_light":"الضوء","care_row_soil":"التربة","care_status_prediction":"~{n} أيام بهذا المعدل ({date})","care_status_prediction_today":"ستجف اليوم بهذا المعدل","care_status_prediction_one":"~يوم واحد بهذا المعدل ({date})","care_status_due":"مستحق بعد {n} أيام ({date})","care_status_due_tomorrow":"مستحق غدًا ({date})","care_status_due_today":"مستحق اليوم","care_status_snoozed":"مؤجل حتى {date}","care_status_awaiting_sensor":"تم {date} · بانتظار المستشعر","care_status_overdue":"متأخر {n} أيام","care_status_overdue_one":"متأخر يومًا واحدًا","care_last":"آخر مرة {date}","care_not_recorded":"لم يُسجَّل بعد","care_every":"كل {n} أيام","care_done":"تم","care_no_list":"اختر قائمة مهام من تكوين ← مهام العناية لتتبع العناية.","care_error":"تعذرت قراءة بيانات العناية من Plant Monitor.","care_needs_plant":"حدّث تكامل Plant لرؤية مهام العناية.","care_card_name":"بطاقة العناية بالنبات","care_confirm_early":"غير مستحق حتى {date}. هل تريد تحديده كمنجز الآن؟","care_confirm_sensor_water":"لم يرصد المستشعر أي ري. هل تريد تحديده كمنجز على أي حال؟","care_confirm_sensor_fertilize":"لم يرصد المستشعر أي تسميد. هل تريد تحديده كمنجز على أي حال؟","care_confirm_done":"تحديد كمنجز","care_done_on":"تم في","care_cancel":"إلغاء","care_snooze":"تأجيل","care_snooze_1d":"يوم واحد","care_snooze_3d":"3 أيام","care_snooze_1w":"أسبوع واحد","care_snooze_pick":"اختر تاريخًا…","care_snooze_set":"تعيين","care_skip":"تخطٍّ","care_skip_hint":"جدولة المرة التالية بعد {n} أيام من تاريخ الاستحقاق هذا","care_all_good":"كل شيء على ما يرام، لا شيء مطلوب الآن","care_reading_moisture":"الرطوبة {value} {unit}","care_reading_conductivity":"الموصلية {value} {unit}","care_reading_min":"الحد الأدنى {min}","agenda_card_name":"جدول العناية بالنباتات","agenda_title_default":"النباتات","agenda_group_today":"اليوم","agenda_group_tomorrow":"غدًا","agenda_group_week":"هذا الأسبوع","agenda_no_area":"بلا منطقة","agenda_summary":"{n} للتنفيذ","agenda_summary_overdue":"{n} متأخرة","agenda_water_all":"ري الكل ({n})","agenda_later":"{n} أخرى لاحقًا","agenda_completed_today":"أُنجز اليوم ({n})","agenda_show":"إظهار","agenda_hide":"إخفاء","agenda_empty":"لا شيء مطلوب خلال الأيام الـ {n} القادمة","agenda_sensor":"المستشعر","settings_scope":"النباتات","settings_area":"المنطقة","settings_floor":"الطابق","settings_label":"التصنيف","settings_exclude_label":"استبعاد النباتات ذات التصنيف","settings_group_by":"التجميع حسب","settings_group_by_due":"تاريخ الاستحقاق","settings_group_by_area":"المنطقة","settings_days":"عدد الأيام القادمة","settings_show_predictions":"إظهار الري المتوقع","settings_show_filters":"إظهار شرائح التصفية","settings_show_tasks":"إظهار المهام الإضافية","agenda_tasks":"المهام"}')},$t=(e,t="en")=>e?.locale?.language||e?.language||t,xt=(e,t)=>{const n=$t(e).toLowerCase().replace("_","-").split("-")[0];return vt[n]?.[t]||vt.en[t]||t},kt=(e,t,n)=>{let a=xt(e,t);for(const[e,t]of Object.entries(n))a=a.split(`{${e}}`).join(String(t));return a},Dt="flower-card",zt="flower-care-card",Ct="flower-care-agenda",At="https://github.com/Olen/lovelace-flower-card",Mt=At,St=`${At}#-flower-care-card`,Et=`${At}#️-flower-care-agenda`,Nt=["moisture","conductivity","temperature","illuminance","humidity","dli"],Tt=(e="en")=>[{label:xt({language:e},"moisture"),value:"moisture"},{label:xt({language:e},"conductivity"),value:"conductivity"},{label:xt({language:e},"temperature"),value:"temperature"},{label:xt({language:e},"illuminance"),value:"illuminance"},{label:xt({language:e},"humidity"),value:"humidity"},{label:xt({language:e},"dli"),value:"dli"},{label:xt({language:e},"dli_24h"),value:"dli_24h"},{label:xt({language:e},"co2"),value:"co2"},{label:xt({language:e},"soil_temperature"),value:"soil_temperature"},{label:xt({language:e},"vpd"),value:"vpd"}],It=(Tt("en"),(e="en")=>[{label:xt({language:e},"care_watering"),value:"care_watering"},{label:xt({language:e},"care_sunlight"),value:"care_sunlight"},{label:xt({language:e},"care_soil"),value:"care_soil"},{label:xt({language:e},"care_pruning"),value:"care_pruning"},{label:xt({language:e},"care_fertilization"),value:"care_fertilization"}]),Ot=It("en"),Pt=(e="en")=>be.map(t=>({label:xt({language:e},t.value),value:t.value})),Lt={care_watering:"mdi:watering-can-outline",care_sunlight:"mdi:white-balance-sunny",care_soil:"mdi:shovel",care_pruning:"mdi:content-cut",care_fertilization:"mdi:bottle-tonic-outline"},jt="mdi:clipboard-check-outline",Ut={water:Lt.care_watering,fertilize:Lt.care_fertilization,repot:"mdi:pot-mix-outline",prune:Lt.care_pruning,light:Lt.care_sunlight,soil:Lt.care_soil};function Ft(e){const t=e.config.time_zone;if(!t)throw new Error("hass.config.time_zone is missing");return{now:new Date,timeZone:t}}const Bt=new Map,Rt=new Set;function Ht(e,t,n,a){n.failed=!1;let s=!0;const i=e.connection.subscribeMessage(r=>{if(Bt.get(t)===n&&n.unsubscribe===i){Rt.delete(t),n.items=r.items,s||qt.listChanged(e,t,a),s=!1;for(const e of n.listeners)e()}},{type:"todo/item/subscribe",entity_id:t});n.unsubscribe=i,i.catch(e=>{Rt.has(t)||(Rt.add(t),console.warn(`${a}: Failed to subscribe to ${t}:`,e)),n.unsubscribe===i&&(n.failed=!0)})}class Zt{constructor(e,t){this.lists=new Set,this.cardName=e,this.onChange=t}items(e){return Bt.get(e)?.items??[]}sync(e,t){for(const e of[...this.lists])t.has(e)||this.release(e);for(const n of t)this.acquire(e,n)}close(){for(const e of[...this.lists])this.release(e)}acquire(e,t){this.lists.add(t);let n=Bt.get(t);void 0===n?n=function(e,t,n){const a={items:[],listeners:new Set,unsubscribe:Promise.resolve(()=>{}),failed:!1};return Bt.set(t,a),Ht(e,t,a,n),a}(e,t,this.cardName):n.failed&&Ht(e,t,n,this.cardName),n.listeners.add(this.onChange)}release(e){this.lists.delete(e);const t=Bt.get(e);void 0!==t&&(t.listeners.delete(this.onChange),0===t.listeners.size&&function(e,t){Bt.delete(e),t.unsubscribe.then(e=>e(),()=>{})}(e,t))}}function Wt(e){const t=e?.care;return t?.todo_list??null}const qt=new class{constructor(){this.entries=new Map}listen(e,t){const n=this.entry(e);n.listeners.add(t),(void 0!==n.result||n.failed)&&t({result:n.result,failed:n.failed})}unlisten(e,t){const n=this.entries.get(e);void 0!==n&&(n.listeners.delete(t),0===n.listeners.size&&this.entries.delete(e))}refresh(e,t,n,a=6e4){const s=this.entries.get(t);void 0!==s&&(s.fetching||Date.now()<=s.fetchedAt+a||this.fetch(e,t,s,n))}listChanged(e,t,n){for(const[a,s]of this.entries)Wt(s.result)===t&&this.fetch(e,a,s,n)}fetch(e,t,n,a){n.fetching?n.stale=!0:(n.fetching=!0,n.fetchedAt=Date.now(),e.callWS({type:"plant/get_info",entity_id:t}).then(s=>{n.result=s.result,this.answered(e,t,n,!1,a)},s=>{console.warn(`${a}: Failed to fetch data for ${t}:`,s),this.answered(e,t,n,!0,a)}))}answered(e,t,n,a,s){n.fetching=!1,this.announce(t,n,a),n.stale&&this.entries.get(t)===n&&(n.stale=!1,this.fetch(e,t,n,s))}announce(e,t,n){if(this.entries.get(e)===t){t.failed=n;for(const e of t.listeners)e({result:t.result,failed:n})}}entry(e){let t=this.entries.get(e);return void 0===t&&(t={result:void 0,failed:!1,fetchedAt:0,fetching:!1,stale:!1,listeners:new Set},this.entries.set(e,t)),t}};class Vt{constructor(e){this.connected=!1,this.host=e,e.addController(this)}setTimeZone(e){e!==this.timeZone&&(this.timeZone=e,this.arm())}hostConnected(){this.connected=!0,this.arm()}hostDisconnected(){this.connected=!1,this.disarm()}arm(){if(this.disarm(),!this.connected||void 0===this.timeZone)return;const e={now:new Date,timeZone:this.timeZone};this.timer=setTimeout(()=>{this.host.requestUpdate(),this.arm()},function(e){return function(e){const t=Te(e),n=Ne(t)+1,a=Date.UTC(t.year,t.month-1,t.day+1),s=a-Pe(new Date(a),e.timeZone),i=[s,a-Pe(new Date(s),e.timeZone)].sort((e,t)=>e-t).map(e=>new Date(e)),r=i.filter(t=>Ne(Ae(t,e.timeZone))===n),o=r.find(t=>{const n=Ae(t,e.timeZone);return 0===n.hour&&0===n.minute})??r[0];if(void 0===o)throw new Error(`No day after ${e.now.toISOString()} in ${e.timeZone}`);return o}(e).getTime()-e.now.getTime()}(e))}disarm(){clearTimeout(this.timer),this.timer=void 0}}class Gt{constructor(e){this.text="",this.onConfirm=null,this.today=null,this.date="",this.host=e}ask(e,t,n=null){this.text=e,this.onConfirm=t,this.today=n,this.date=n??"",this.host.requestUpdate()}setDate(e){this.date=e}close(){null!==this.onConfirm&&(this.onConfirm=null,this.host.requestUpdate())}confirm(){const e=this.onConfirm;if(null===e)throw new Error("No action to confirm");if(null===this.today)e(null);else{if(t=this.date,n=this.today,!(De.test(t)&&t<=n))return;e(this.date)}var t,n;this.close()}renderDateField(e){return null===this.today?q:Z`
            <label class="care-done-on">
                ${xt(e,"care_done_on")}
                <input type="date" required max="${this.today}" .value="${this.date}"
                    @input="${e=>this.setDate(e.target.value)}">
            </label>`}render(e){if(null===this.onConfirm)return Z``;const t=xt(e,"care_confirm_done");return Z`
            <ha-dialog
                open
                type="alert"
                width="small"
                header-title="${t}"
                @closed="${()=>this.close()}"
            >
                <div>${this.text}</div>
                ${this.renderDateField(e)}
                <div slot="footer" class="care-confirm-actions">
                    <ha-button appearance="plain" @click="${()=>this.close()}">
                        ${xt(e,"care_cancel")}
                    </ha-button>
                    <ha-button appearance="accent" @click="${()=>this.confirm()}">
                        ${xt(e,"care_confirm_done")}
                    </ha-button>
                </div>
            </ha-dialog>
        `}}function Qt(e){return _t(e.key)?jt:Ut[e.key]}function Yt(e,t){return void 0!==t.task?t.task.summary:xt(e,`care_row_${t.key}`)}function Kt(e,t,n){const a=function(e,t){switch(e.kind){case"none":return null;case"prediction":{const n=Ze(e.at,t);return 0===n?{key:"care_status_prediction_today"}:1===n?{key:"care_status_prediction_one",date:e.at}:{key:"care_status_prediction",n,date:e.at}}case"due":return 1===e.days?{key:"care_status_due_tomorrow",date:e.date}:{key:"care_status_due",n:e.days,date:e.date};case"snoozed":return{key:"care_status_snoozed",date:e.date};case"awaiting_sensor":return{key:"care_status_awaiting_sensor",date:e.date};case"due_today":return{key:"care_status_due_today"};case"overdue":return 1===e.days?{key:"care_status_overdue_one"}:{key:"care_status_overdue",n:e.days}}}(t.status,n);if(null===a)return"";const s={};return void 0!==a.n&&(s.n=a.n),void 0!==a.date&&(s.date=He(a.date,$t(e),n.timeZone)),kt(e,a.key,s)}function Jt(e,t,n,a,s,i){const r=function(e){if(null===e.done)return null;if(e.done.sensor){if("water"!==e.key&&"fertilize"!==e.key)throw new Error(`No sensor closes the ${e.key} row`);return{key:`care_confirm_sensor_${e.key}`,date:null}}if("solid"===e.done.emphasis)return null;if("due"!==e.status.kind&&"snoozed"!==e.status.kind)throw new Error(`An outlined Done on the ${e.key} row needs a due date`);return{key:"care_confirm_early",date:e.status.date}}(s);if(null===r)return void Xt(e,n,s,i);const o=Ft(e),l={};null!==r.date&&(l.date=He(r.date,$t(e),o.timeZone));const c=function(e,t){return we(t.key)&&void 0!==e.services.plant?.mark_cared}(e,s)?function(e){return Oe(Ne(Te(e)))}(o):null;t.ask(kt(e,r.key,l),t=>{null===t||t===c?Xt(e,n,s,i):function(e,t,n,a,s){if(!we(n.key))throw new Error(`Plant does not record the ${n.key} row`);e.callService("plant","mark_cared",{care:n.key,date:a},{entity_id:t}).catch(e=>console.warn(`${s}: Failed to mark ${n.key} as done on ${a}:`,e))}(e,a,s,t,i)},c)}function Xt(e,t,n,a){if(null===n.done)throw new Error(`Cannot complete the ${n.key} row`);for(const s of n.done.uids)e.callService("todo","update_item",{item:s,status:"completed"},{entity_id:t}).catch(e=>console.warn(`${a}: Failed to mark ${n.key} as done:`,e))}function en(e,t,n,a,s){const i=n.snooze;if(null===i)throw new Error(`Cannot snooze the ${n.key} row`);const r=Ft(e);for(const o of i.items){const i=a(o,r);e.callService("todo","update_item",{item:o.uid,...i},{entity_id:t}).catch(e=>console.warn(`${s}: Failed to snooze ${n.key}:`,e))}}function tn(e,t,n,a,s){en(e,t,n,(e,t)=>function(e,t,n){return Be(e,function(e,t,n){const a=Ne(Te(n));return Oe((null===e?a:Math.max(a,Ie(e,n.timeZone)))+t)}(e,t,n),n)}(e.due,a,t),s)}function nn(e,t,n,a,s){en(e,t,n,(e,t)=>Be(e.due,a,t),s)}function an(e,t,n,a){const s=Re(n);if(null===s)throw new Error(`Cannot skip the ${n.key} row`);en(e,t,n,(e,t)=>function(e,t,n){return Be(e,Oe((null===e?Ne(Te(n)):Ie(e,n.timeZone))+t),n)}(e.due,s,t),a)}class sn{constructor(e,t,n=6e4){this.care=void 0,this.careError=!1,this.readings={},this.plantInfo=void 0,this.onPlantInfo=e=>this.takePlantInfo(e),this.host=e,this.cardName=t,this.plantInfoMaxAgeMs=n,this.todo=new Zt(t,()=>e.requestUpdate()),this.dialog=new Gt(e),this.midnight=new Vt(e),e.addController(this)}update(e,t){this.hass=e,this.midnight.setTimeZone(e.config.time_zone),this.watchPlant(t),void 0!==t&&qt.refresh(e,t,this.cardName,this.plantInfoMaxAgeMs),this.syncTodoSubscription()}hostConnected(){void 0!==this.plant&&(qt.listen(this.plant,this.onPlantInfo),void 0!==this.hass&&qt.refresh(this.hass,this.plant,this.cardName,this.plantInfoMaxAgeMs)),this.syncTodoSubscription()}hostDisconnected(){void 0!==this.plant&&qt.unlisten(this.plant,this.onPlantInfo),this.todo.close()}dispose(){this.hostDisconnected(),this.midnight.hostDisconnected(),this.host.removeController(this),this.host.removeController(this.midnight)}setPlantInfo(e){this.plantInfo=e,this.care=e.care??null,this.readings=function(e){const t={};for(const n of["moisture","conductivity"]){if(!(n in e))continue;const a=it(e[n]);null!==a?t[n]=a:console.warn(`Ignoring unparsable ${n} reading:`,e[n])}return t}(e),this.syncTodoSubscription(),this.host.requestUpdate()}takePlantInfo(e){if(this.careError=e.failed,void 0===e.result){if(!e.failed)throw new Error(`${this.cardName}: plant info without a result`);this.host.requestUpdate()}else this.setPlantInfo(e.result)}rows(e,t){const n=this.care??null,a=qe(n,this.requireHass().states),s=n?.todo_list??null,i={plantEntityId:e.entity_id,attributes:e.attributes,care:n,items:null===s?[]:this.todo.items(s),lastDone:a.lastDone,nextWatering:a.nextWatering,readings:this.readings};return[...ht(i,t),...yt(i,t)]}statusText(e,t){return Kt(this.requireHass(),e,t)}pressDone(e){Jt(this.requireHass(),this.dialog,this.list(e),this.requirePlant(),e,this.cardName)}snooze(e,t){tn(this.requireHass(),this.list(e),e,t,this.cardName)}snoozeUntil(e,t){nn(this.requireHass(),this.list(e),e,t,this.cardName)}skip(e){an(this.requireHass(),this.list(e),e,this.cardName)}closeDialogs(){this.dialog.close()}renderConfirmDialog(){return this.dialog.render(this.requireHass())}requireHass(){if(void 0===this.hass)throw new Error(`${this.cardName}: hass is not set yet`);return this.hass}requirePlant(){if(void 0===this.plant)throw new Error(`${this.cardName}: no plant is set`);return this.plant}list(e){const t=this.care?.todo_list;if(!t)throw new Error(`No to-do list for the ${e.key} row`);return t}watchPlant(e){e!==this.plant&&(void 0!==this.plant&&qt.unlisten(this.plant,this.onPlantInfo),this.plant=e,this.care=void 0,this.careError=!1,this.readings={},this.plantInfo=void 0,this.todo.close(),this.dialog.close(),void 0!==e&&this.host.isConnected&&qt.listen(e,this.onPlantInfo))}syncTodoSubscription(){if(!this.host.isConnected||void 0===this.care||void 0===this.hass)return;const e=this.care?.todo_list??null;this.todo.sync(this.hass,null===e?new Set:new Set([e]))}}const rn=[{days:1,label:"care_snooze_1d"},{days:3,label:"care_snooze_3d"},{days:7,label:"care_snooze_1w"}];function on(e){return t=>{t.stopPropagation(),e()}}function ln(e){return"solid"===e.emphasis?"accent":"outlined"}function cn(e){return t=>{t.target===t.currentTarget&&("Enter"!==t.key&&" "!==t.key||(t.preventDefault(),e()))}}function dn(e,t,n){const a=xt(e,"care_snooze");return Z`
        <span class="care-row-actions">
            ${null===t.snooze?q:Z`
                <button class="care-icon-button" title="${a}" aria-label="${a}"
                    @click="${on(n.toggleSnoozeMenu)}">
                    <ha-icon .icon="${"mdi:alarm-snooze"}"></ha-icon>
                </button>`}
            ${null===t.done?q:Z`
                <ha-button size="s" appearance="${ln(t.done)}" @click="${on(n.pressDone)}">
                    ${xt(e,"care_done")}
                </ha-button>`}
        </span>`}function un(e){e.stopPropagation();const t=e.currentTarget.closest("form");if(null===t)throw new Error("The Set button is not inside the date form");t.requestSubmit()}function hn(e,t,n,a,s){return n&&null!==t.snooze?Z`
        <div class="care-snooze-menu">
            ${rn.map(t=>Z`
                <ha-button size="s" appearance="outlined" @click="${on(()=>s.snooze(t.days))}">
                    +${xt(e,t.label)}
                </ha-button>`)}
            ${function(e,t,n){const a=Re(t);if(null===a)return q;const s=kt(e,"care_skip_hint",{n:a});return Z`
        <ha-button size="s" appearance="outlined" title="${s}" @click="${on(n)}">
            ${xt(e,"care_skip")}
        </ha-button>`}(e,t,s.skip)}
            <form class="care-snooze-date" @submit="${i=s.snoozeUntil,e=>{e.preventDefault();const t=e.currentTarget.elements.namedItem("date");i(t.value)}}">
                <input type="date" name="date" required min="${function(e){return Oe(Ne(Te(e))+1)}(a)}"
                    aria-label="${xt(e,"care_snooze_pick")}" title="${xt(e,"care_snooze_pick")}">
                <ha-button size="s" appearance="outlined" @click="${un}">${xt(e,"care_snooze_set")}</ha-button>
            </form>
        </div>`:q;var i}const gn=["full","folded","compact"];var pn,_n,mn,fn,yn,wn;!function(e){e.Full="full",e.Compact="compact"}(pn||(pn={})),function(e){e.language="language",e.system="system",e.comma_decimal="comma_decimal",e.decimal_comma="decimal_comma",e.space_comma="space_comma",e.none="none"}(_n||(_n={})),function(e){e.language="language",e.system="system",e.am_pm="12",e.twenty_four="24"}(mn||(mn={})),function(e){e.local="local",e.server="server"}(fn||(fn={})),function(e){e.language="language",e.system="system",e.DMY="DMY",e.MDY="MDY",e.YMD="YMD"}(yn||(yn={})),function(e){e.language="language",e.monday="monday",e.tuesday="tuesday",e.wednesday="wednesday",e.thursday="thursday",e.friday="friday",e.saturday="saturday",e.sunday="sunday"}(wn||(wn={}));const bn=(e,t,n)=>{const a=t?(e=>{switch(e.number_format){case _n.comma_decimal:return["en-US","en"];case _n.decimal_comma:return["de","es","it"];case _n.space_comma:return["fr","sv","cs"];case _n.system:return;default:return e.language}})(t):void 0;if(Number.isNaN=Number.isNaN||function e(t){return"number"==typeof t&&e(t)},(null==t?void 0:t.number_format)!==_n.none&&!Number.isNaN(Number(e))&&Intl)try{return new Intl.NumberFormat(a,vn(e,n)).format(Number(e))}catch(t){return console.error(t),new Intl.NumberFormat(void 0,vn(e,n)).format(Number(e))}return"string"==typeof e?e:`${((e,t=2)=>Math.round(e*Math.pow(10,t))/Math.pow(10,t))(e,null==n?void 0:n.maximumFractionDigits).toString()}${"currency"===(null==n?void 0:n.style)?` ${n.currency}`:""}`},vn=(e,t)=>{const n=Object.assign({maximumFractionDigits:2},t);if("string"!=typeof e)return n;if(!t||!t.minimumFractionDigits&&!t.maximumFractionDigits){const t=e.indexOf(".")>-1?e.split(".")[1].length:0;n.minimumFractionDigits=t,n.maximumFractionDigits=t}return n},$n=(new Set(["fan","input_boolean","light","switch","group","automation"]),(e,t,n,a)=>{a=a||{},n=n??{};const s=new Event(t,{bubbles:void 0===a.bubbles||a.bubbles,cancelable:Boolean(a.cancelable),composed:void 0===a.composed||a.composed});return s.detail=n,e.dispatchEvent(s),s});new Set(["call-service","divider","section","weblink","cast","select"]);const xn=e=>{const t=e.state.trim();if(""===t)return NaN;const n=Number(t);return Number.isFinite(n)?n:NaN},kn=(e,t)=>{$n(e,"hass-more-info",{entityId:t},{bubbles:!1,composed:!0})},Dn=()=>"undefined"==typeof document?"en":document.documentElement?.lang||"en",zn=e=>e?.startsWith("media-source://")??!1,Cn=(e,t,n)=>{zn(t)?(async(e,t)=>{if(!zn(t))return t;try{return(await e.callWS({type:"media_source/resolve_media",media_content_id:t})).url}catch(e){return console.error("Failed to resolve media source:",e),""}})(e,t).then(n):n(t||void 0)},An=(e,t)=>!e&&!!t,Mn=(e,t,n)=>{if("string"==typeof n&&n)return n;const a=e;return"object"==typeof n&&null!==n?a.formatEntityName(t,n):a.formatEntityName(t)},Sn=()=>{const e={number:{min:0,max:100,step:1,mode:"box",unit_of_measurement:"%"}},t={field:"battery_sensor",operator:"exists"};return[{name:"battery_warn_level",visible:t,selector:e},{name:"battery_ok_level",visible:t,selector:e}]};function En(e){return"number"==typeof e&&Number.isFinite(e)}function Nn(e){if(void 0!==e){if(!Array.isArray(e))throw new Error("extra_bars must be a list");e.forEach((e,t)=>{if("object"!=typeof e||null===e||"string"!=typeof e.entity||""===e.entity)throw new Error(`extra_bars[${t}] needs an entity`);for(const n of["name","icon"])if(void 0!==e[n]&&"string"!=typeof e[n])throw new Error(`extra_bars[${t}].${n} must be text, not "${e[n]}"`);for(const n of["min","max"])if(void 0!==e[n]&&!En(e[n]))throw new Error(`extra_bars[${t}].${n} must be a number, not "${e[n]}"`);const n=e.min??0,a=e.max??100;if(n>=a)throw new Error(`extra_bars[${t}] (${e.entity}): min (${n}) must be below max (${a})`)})}}const Tn=(e,t,n="en")=>e&&t&&0!==t.length?It(n).filter(e=>t.includes(e.value)).map(t=>({key:t.value,label:t.label,icon:Lt[t.value],text:e[t.value]})).filter(e=>"string"==typeof e.text&&""!==e.text.trim()):[],In=e=>Z`
    ${e.map(e=>Z`
        <div class="care-item">
            <div class="care-heading">
                <ha-icon .icon="${e.icon}"></ha-icon>
                <span>${e.label}</span>
            </div>
            <div class="care-text">${e.text}</div>
        </div>
    `)}
`,On=(e,t,n,a,s)=>{const i=$t(e),r=Tn(t,n,i);return Z`
        <ha-dialog
            open
            header-title="${a}"
            @closed="${()=>s()}"
        >
            ${r.length>0?Z`<div class="care-info care-info--dialog">${In(r)}</div>`:Z`<div class="care-info-empty">${xt({language:i},"no_care_info")}</div>`}
        </ha-dialog>
    `},Pn=e=>e.fields??Ot.map(e=>e.value),Ln=(e,t="en")=>({open:!0,fields:Pn(e),title:e.title??xt({language:t},"care")}),jn=[{threshold:90,icon:"mdi:battery"},{threshold:80,icon:"mdi:battery-90"},{threshold:70,icon:"mdi:battery-80"},{threshold:60,icon:"mdi:battery-70"},{threshold:50,icon:"mdi:battery-60"},{threshold:40,icon:"mdi:battery-50"},{threshold:30,icon:"mdi:battery-40"},{threshold:20,icon:"mdi:battery-30"},{threshold:10,icon:"mdi:battery-20"},{threshold:0,icon:"mdi:battery-10"}],Un=e=>{const t=e.config;if(!t?.battery_sensor)return Z``;const n=t.battery_sensor,a=e._hass.states[n];if(!a)return Z``;const s=parseInt(a.state),{icon:i,color:r}=((e,t,n)=>{const a=jn.find(({threshold:t})=>e>t),s=void 0===a?"mdi:battery-alert-variant-outline":a.icon;let i;return i=e>=n?"var(--success-color, #43a047)":e>=t?"var(--warning-color, #ffa600)":"var(--error-color, #db4437)",{icon:s,color:i}})(s,t.battery_warn_level??20,t.battery_ok_level??40),o=()=>kn(e,n);return Z`
        <div class="battery tooltip" role="button" tabindex="0" aria-label="${s}%"
            @click="${e=>{e.stopPropagation(),o()}}" @keydown="${cn(o)}">
            <div class="tip" style="text-align:center;">${s}%</div>
            <ha-icon .icon="${i}" style="color: ${r}"></ha-icon>
        </div>
    `},Fn=e=>{const t=e.config?.extra_badges;return t&&0!==t.length?t.map(t=>((e,t)=>{if((e=>"care_info"===e.type)(t))return((e,t)=>{const{icon:n,color:a,tip:s}=((e,t="en")=>({icon:e.icon??"mdi:sprout",color:e.color??"var(--secondary-text-color)",tip:e.title??xt({language:t},"care")}))(t,$t(e._hass)),i=()=>e.openCareDialog(t);return Z`
        <div class="extra-badge tooltip" role="button" tabindex="0" aria-label="${s}"
            @click="${e=>{e.stopPropagation(),i()}}" @keydown="${cn(i)}">
            <div class="tip" style="text-align:center;">${s}</div>
            <ha-icon .icon="${n}" style="color: ${a}"></ha-icon>
        </div>
    `})(e,t);if(t.text){const e="none"===t.icon?.toLowerCase(),n=t.color||"var(--secondary-text-color)";if(e&&t.show_state)return Z`
                <div class="extra-badge tooltip">
                    <div class="tip" style="text-align:center;">${t.text}</div>
                    <span class="badge-text" style="color: ${n}">${t.text}</span>
                </div>
            `;const a=e?"":t.icon||"mdi:information";return Z`
            <div class="extra-badge tooltip">
                <div class="tip" style="text-align:center;">${t.text}</div>
                ${e?"":Z`<ha-icon .icon="${a}" style="color: ${n}"></ha-icon>`}
                ${t.show_state?Z`<span class="badge-text">${t.text}</span>`:""}
            </div>
        `}if(!t.entity&&t.icon){const e=t.color||"var(--secondary-text-color)";return Z`
            <div class="extra-badge">
                <ha-icon .icon="${t.icon}" style="color: ${e}"></ha-icon>
            </div>
        `}if(!t.entity)return Z``;const n=t.entity,a=e._hass.states[n];if(!a)return Z``;const s=n.startsWith("binary_sensor."),i=a.state,r=Mn(e._hass,a);let o,l,c,d=t.icon||a.attributes.icon;if(!d)if(s){const e=a.attributes.device_class,t="on"===i,n={battery:["mdi:battery","mdi:battery-outline"],battery_charging:["mdi:battery-charging","mdi:battery"],cold:["mdi:snowflake","mdi:snowflake-off"],connectivity:["mdi:check-network-outline","mdi:close-network-outline"],door:["mdi:door-open","mdi:door-closed"],garage_door:["mdi:garage-open","mdi:garage"],gas:["mdi:alert-circle","mdi:check-circle"],heat:["mdi:fire","mdi:fire-off"],light:["mdi:brightness-7","mdi:brightness-5"],lock:["mdi:lock-open","mdi:lock"],moisture:["mdi:water","mdi:water-off"],motion:["mdi:motion-sensor","mdi:motion-sensor-off"],moving:["mdi:arrow-right","mdi:octagon"],occupancy:["mdi:home","mdi:home-outline"],opening:["mdi:square-outline","mdi:square"],plug:["mdi:power-plug","mdi:power-plug-off"],power:["mdi:power","mdi:power-off"],presence:["mdi:home","mdi:home-outline"],problem:["mdi:alert-circle","mdi:check-circle"],running:["mdi:play","mdi:stop"],safety:["mdi:alert-circle","mdi:check-circle"],smoke:["mdi:smoke-detector-alert","mdi:smoke-detector"],sound:["mdi:music-note","mdi:music-note-off"],tamper:["mdi:alert-circle","mdi:check-circle"],update:["mdi:package-up","mdi:package"],vibration:["mdi:vibrate","mdi:vibrate-off"],window:["mdi:window-open","mdi:window-closed"]};d=e&&n[e]?t?n[e][0]:n[e][1]:t?"mdi:checkbox-marked-circle":"mdi:checkbox-blank-circle-outline"}else d="mdi:information";if(o=s&&!t.attribute?"on"===i?t.color_on||"var(--primary-color)":t.color_off||"var(--disabled-text-color)":t.color||"var(--secondary-text-color)",t.attribute){const n=a.attributes[t.attribute];if(c=t.attribute,null==n)l="N/A";else if("last_changed"===t.attribute||"last_updated"===t.attribute){const e="last_changed"===t.attribute?a.last_changed:a.last_updated;l=e?new Date(e).toLocaleString():String(n)}else l=e._hass.formatEntityAttributeValue(a,t.attribute)}else c=r,l=e._hass.formatEntityState(a);const u=`${c}: ${l}`,h=()=>kn(e,n);return Z`
        <div class="extra-badge tooltip" role="button" tabindex="0" aria-label="${u}"
            @click="${e=>{e.stopPropagation(),h()}}" @keydown="${cn(h)}">
            <div class="tip" style="text-align:center;">${u}</div>
            <ha-icon .icon="${d}" style="color: ${o}"></ha-icon>
            ${t.show_state?Z`<span class="badge-text">${l}</span>`:""}
        </div>
    `})(e,t)):Z``},Bn=(e,t)=>((e,t,n)=>null==n?bn(e.state,t):bn(e.state,t,{minimumFractionDigits:n,maximumFractionDigits:n}))(t,e._hass.locale,e._hass.entities[t.entity_id]?.display_precision),Rn=Z`<math style="display: inline-grid;" xmlns="http://www.w3.org/1998/Math/MathML"><mrow><mfrac><mrow><mn>mol</mn></mrow><mrow><mn>d</mn><mn>⋅</mn><msup><mn>m</mn><mn>2</mn></msup></mrow></mfrac></mrow></math>`,Hn=(e,t)=>bn(e,t,{maximumFractionDigits:10}),Zn=(e,t)=>{const n=e.config?.display_type===pn.Compact,a=e.config?.bars_per_row??(n?1:2),s=1===a,i=((e,t)=>Object.values(e).reduce((e,n,a)=>{const s=Math.floor(a/t);return e[s]||(e[s]=[]),e[s].push(n),e},[]))(t,a),r="attributes "+(s?"width-100":"");return i.map(t=>Z`<div class="${r}">${t.map(t=>t?Z`${((e,t)=>{const{max:n,min:a}=t.limits,s=t.unit_of_measurement,i="lx"===t.unit_of_measurement,r=t.icon||"mdi:help-circle-outline",o=t.current??0,l=!isNaN(o)&&null!=o,c=t.display_state,d=!i||o<=0||a<=0?100*Math.max(0,Math.min(1,(o-a)/(n-a))):100*Math.max(0,Math.min(1,(Math.log(o)-Math.log(a))/(Math.log(n)-Math.log(a)))),u=t.label??((e,t)=>{const n=e?.localize?.(`component.plant.entity.sensor.${t}.name`);return n||xt(e,t)})(e._hass,t.name),h=l?Z`${u}: ${o} ${s}<br>(${a} ~ ${n} ${s})`:e._hass.localize("state.default.unavailable"),g="dli"===t.name||"dli_24h"===t.name?Rn:s,p=e.config?.display_type===pn.Compact,_=e.config?.bars_per_row??(p?1:2),m=!(e.config?.hide_units??p),f=e.config?.show_limits??!1,y=1===_,w=`attribute tooltip ${y?"width-100":""}${y&&m?" has-units":""}${f?" has-limits":""}`,b=()=>kn(e,t.sensor),v=l?`${u}: ${c} ${s}`:`${u}: ${e._hass.localize("state.default.unavailable")}`;return Z`
        <div class="${w}" role="button" tabindex="0" aria-label="${v}"
            @click="${b}" @keydown="${cn(b)}">
            <div class="tip" style="text-align:center;">${h}</div>
            <ha-icon .icon="${r}"></ha-icon>
            <div class="meter red">
                <span class="${l?o<a||o>n?"bad":"good":"unavailable"}" style="width: 100%;"></span>
            </div>
            <div class="meter-wrap">
                <div class="meter green">
                    <span class="${l?o>n?"bad":"good":"unavailable"}" style="width:${l?d:"0"}%;"></span>
                </div>
                ${f?Z`<div class="limits"><span class="min">${Hn(a,e._hass?.locale)}</span><span class="max">${Hn(n,e._hass?.locale)}</span></div>`:""}
            </div>
            <div class="meter red">
                <span class="bad" style="width:${l?o>n?100:0:"0"}%;"></span>
            </div>
            ${m?Z`<div class="header"><span class="value">${c}</span>&nbsp;<span class='unit'>${g}</span></div>`:""}
        </div>
    `})(e,t)}`:"")}</div>`).flat()};function Wn(e,t,n){return Z`
        <ha-dialog open header-title="${t}" @closed="${()=>n()}">
            <div class="image-dialog">
                <img src="${e}" alt="${t}">
            </div>
        </ha-dialog>
    `}function qn(e){const t=e.displayType===pn.Compact?"header-compact":"header",n=e.hideImage?" no-image":"",a=Mn(e.hass,e.stateObj,e.name),s=e.stateObj.attributes.species,i="problem"==e.stateObj.state.toLowerCase()?"alert-circle-outline":"";return Z`
            <div class="${t}${n}" @click="${()=>e.onClick()}">
                ${e.hideImage?"":function(e,t){const n=e.imageUrl||"data:image/svg+xml;base64,PHN2ZyB4bWxucz0naHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmcnIHByZXNlcnZlQXNwZWN0UmF0aW89InhNaWRZTWlkIG1lZXQiIGZvY3VzYWJsZT0iZmFsc2UiIHJvbGU9ImltZyIgYXJpYS1oaWRkZW49InRydWUiIHZpZXdCb3g9IjAgMCAyNCAyNCI+CiAgICAgIDxnPgogICAgICA8IS0tP2xpdCQ0MTM0MjMxNjkkLS0+PHBhdGggZD0iTTMsMTNBOSw5IDAgMCwwIDEyLDIyQzEyLDE3IDcuOTcsMTMgMywxM00xMiw1LjVBMi41LDIuNSAwIDAsMSAxNC41LDhBMi41LDIuNSAwIDAsMSAxMiwxMC41QTIuNSwyLjUgMCAwLDEgOS41LDhBMi41LDIuNSAwIDAsMSAxMiw1LjVNNS42LDEwLjI1QTIuNSwyLjUgMCAwLDAgOC4xLDEyLjc1QzguNjMsMTIuNzUgOS4xMiwxMi41OCA5LjUsMTIuMzFDOS41LDEyLjM3IDkuNSwxMi40MyA5LjUsMTIuNUEyLjUsMi41IDAgMCwwIDEyLDE1QTIuNSwyLjUgMCAwLDAgMTQuNSwxMi41QzE0LjUsMTIuNDMgMTQuNSwxMi4zNyAxNC41LDEyLjMxQzE0Ljg4LDEyLjU4IDE1LjM3LDEyLjc1IDE1LjksMTIuNzVDMTcuMjgsMTIuNzUgMTguNCwxMS42MyAxOC40LDEwLjI1QzE4LjQsOS4yNSAxNy44MSw4LjQgMTYuOTcsOEMxNy44MSw3LjYgMTguNCw2Ljc0IDE4LjQsNS43NUMxOC40LDQuMzcgMTcuMjgsMy4yNSAxNS45LDMuMjVDMTUuMzcsMy4yNSAxNC44OCwzLjQxIDE0LjUsMy42OUMxNC41LDMuNjMgMTQuNSwzLjU2IDE0LjUsMy41QTIuNSwyLjUgMCAwLDAgMTIsMUEyLjUsMi41IDAgMCwwIDkuNSwzLjVDOS41LDMuNTYgOS41LDMuNjMgOS41LDMuNjlDOS4xMiwzLjQxIDguNjMsMy4yNSA4LjEsMy4yNUEyLjUsMi41IDAgMCwwIDUuNiw1Ljc1QzUuNiw2Ljc0IDYuMTksNy42IDcuMDMsOEM2LjE5LDguNCA1LjYsOS4yNSA1LjYsMTAuMjVNMTIsMjJBOSw5IDAgMCwwIDIxLDEzQzE2LDEzIDEyLDE3IDEyLDIyWiI+PC9wYXRoPgogICAgICA8L2c+Cjwvc3ZnPgo=";if(!e.imageLightbox)return Z`<img src="${n}" alt="">`;const a=()=>e.onImageClick?.();return Z`<img
        src="${n}"
        class="has-lightbox"
        role="button"
        tabindex="0"
        alt="${t}"
        @click="${e=>{e.stopPropagation(),a()}}"
        @keydown="${cn(a)}">`}(e,a)}
                <span id="name" role="button" tabindex="0" @keydown="${cn(()=>e.onClick())}"> ${a} <ha-icon .icon="mdi:${i}"></ha-icon>
                </span>
                <span id="battery">${e.badges}</span>
                ${e.hideSpecies?"":Z`<span id="species">${s}</span>`}
            </div>`}var Vn=function(e,t,n,a){var s,i=arguments.length,r=i<3?t:null===a?a=Object.getOwnPropertyDescriptor(t,n):a;if("object"==typeof Reflect&&"function"==typeof Reflect.decorate)r=Reflect.decorate(e,t,n,a);else for(var o=e.length-1;o>=0;o--)(s=e[o])&&(r=(i<3?s(r):i>3?s(t,n,r):s(t,n))||r);return i>3&&r&&Object.defineProperty(t,n,r),r};function Gn(e){if(Ge(e.show_care),void 0!==e.display_type&&!gn.includes(e.display_type))throw new Error(`Unknown display_type "${e.display_type}"; use one of: ${gn.join(", ")}`)}window.customCards=window.customCards||[],window.customCards.some(e=>e.type===zt)||window.customCards.push({type:zt,name:xt({language:Dn()},"care_card_name"),preview:!0,description:"Care tasks for a plant from https://github.com/Olen/homeassistant-plant",documentationURL:St,getEntitySuggestion:(e,t)=>"plant"!==t.split(".")[0]?null:[{label:xt(e,"settings_full"),config:{type:`custom:${zt}`,entity:t,display_type:"full"}},{label:xt(e,"settings_folded"),config:{type:`custom:${zt}`,entity:t,display_type:"folded"}},{label:xt(e,"settings_compact"),config:{type:`custom:${zt}`,entity:t,display_type:"compact"}}]});class Qn extends le{constructor(){super(...arguments),this.unfoldByDefault=!0,this.flipped=new Set,this._snoozeMenuRow=null,this._careDialogOpen=!1,this._imageDialogOpen=!1,this._careDialogFields=[],this._careDialogTitle="",this.careTasks=new sn(this,"Flower care card")}set hass(e){this._hass=e,this.careTasks.update(e,this.config?.entity),this.stateObj=this.config?.entity?e.states[this.config.entity]:void 0;const t=this.stateObj?.attributes.entity_picture;t!==this._lastEntityPicture&&(this._lastEntityPicture=t,this._resolveEntityPicture(e,t))}_resolveEntityPicture(e,t){Cn(e,t,e=>{this._resolvedImageUrl=e,this.requestUpdate()})}static getConfigForm(){const e=Dn();return{schema:[{name:"entity",required:!0,selector:{entity:{domain:"plant"}}},{name:"name",selector:{entity_name:{}},context:{entity:"entity"}},{name:"battery_sensor",selector:{entity:{domain:"sensor",device_class:"battery"}}},...Sn(),{type:"expandable",name:"",title:xt({language:e},"settings_care_info"),schema:[{name:"show_care",selector:{select:{multiple:!0,options:Pt(e)}}},{name:"show_tasks",default:!0,selector:{boolean:{}}}]},{type:"expandable",name:"",title:xt({language:e},"settings_appearance"),schema:[{name:"display_type",selector:{select:{options:[{value:"full",label:xt({language:e},"settings_full")},{value:"folded",label:xt({language:e},"settings_folded")},{value:"compact",label:xt({language:e},"settings_compact")}]}}},{name:"hide_species",selector:{boolean:{}}},{name:"hide_image",selector:{boolean:{}}}]}],assertConfig:Gn,computeLabel:t=>({display_type:xt({language:e},"settings_display_type"),battery_sensor:xt({language:e},"settings_battery_sensor"),battery_warn_level:xt({language:e},"settings_battery_warn_level"),battery_ok_level:xt({language:e},"settings_battery_ok_level"),show_care:xt({language:e},"settings_show_care_info"),show_tasks:xt({language:e},"settings_show_tasks"),hide_species:xt({language:e},"settings_hide_species"),hide_image:xt({language:e},"settings_hide_image")}[t.name])}}static getStubConfig(e){return{entity:Object.keys(e.states).find(e=>e.startsWith("plant."))??"plant.my_plant",display_type:"full"}}setConfig(e){var t;this.config=function(e){if(!e.entity)throw new Error("You need to define an entity");return Gn(e),e}(e),this.unfoldByDefault="compact"!==(t=this.config.display_type)&&"folded"!==t,this.flipped=new Set}getCardSize(){return 6}getGridOptions(){return{columns:12,min_columns:6,rows:"auto"}}isUnfolded(e){return this.unfoldByDefault!==this.flipped.has(e)}toggleRow(e){const t=new Set(this.flipped);t.has(e)?t.delete(e):t.add(e),this.flipped=t}toggleSnoozeMenu(e){this._snoozeMenuRow=this._snoozeMenuRow===e?null:e}snooze(e,t){this.careTasks.snooze(e,t),this._snoozeMenuRow=null}snoozeUntil(e,t){this.careTasks.snoozeUntil(e,t),this._snoozeMenuRow=null}skip(e){this.careTasks.skip(e),this._snoozeMenuRow=null}openCareDialog(e){const{open:t,fields:n,title:a}=Ln(e,$t(this._hass));this._careDialogFields=n,this._careDialogTitle=a,this._careDialogOpen=t}_closeCareDialog(){this._careDialogOpen=!1}renderCareDialog(){const e=this.stateObj?.attributes;return On(this._hass,e,this._careDialogFields,this._careDialogTitle,()=>this._closeCareDialog())}openImageDialog(){this._imageDialogOpen=!0}_closeImageDialog(){this._imageDialogOpen=!1}renderImageDialog(){const e=this.stateObj?Mn(this._hass,this.stateObj,this.config?.name):"";return Wn(this._resolvedImageUrl,e,()=>this._closeImageDialog())}renderSubLine(e){if(!we(e.key))return q;const t=this.readingParts(e);return null===e.lastDone?t.push(xt(this._hass,"care_not_recorded")):t.push(kt(this._hass,"care_last",{date:He(e.lastDone,$t(this._hass),Ft(this._hass).timeZone)})),null!==e.intervalDays&&t.push(kt(this._hass,"care_every",{n:e.intervalDays})),Z`<div class="care-row-sub">${t.join(" · ")}</div>`}readingParts(e){const t=e.reading;if(null===t)return[];const n="water"===e.key?"care_reading_moisture":"care_reading_conductivity";return[kt(this._hass,n,{value:t.value,unit:t.unit}),kt(this._hass,"care_reading_min",{min:`${t.min} ${t.unit}`})]}renderMoistureBar(e){return"water"!==e.key||null===e.reading||null===e.reading.barFraction?q:Z`<div class="care-progress"><div class="moisture" style="width: ${100*e.reading.barFraction}%"></div></div>`}renderProgress(e){if(null===e.progress)return q;const t="overdue"===e.status.kind?"overdue":"";return Z`<div class="care-progress"><div class="${t}" style="width: ${100*e.progress}%"></div></div>`}renderRow(e,t){const n=this.isUnfolded(e.key),a=dn(this._hass,e,{toggleSnoozeMenu:()=>this.toggleSnoozeMenu(e.key),pressDone:()=>this.careTasks.pressDone(e)});return Z`
            <div class="care-row care-row-${e.key} ${et(e)} ${n?"":"folded"}">
                <div class="care-row-head">
                    <div class="care-row-toggle" role="button" tabindex="0" aria-expanded="${n}"
                        @click="${()=>this.toggleRow(e.key)}" @keydown="${cn(()=>this.toggleRow(e.key))}">
                        <ha-icon .icon="${Qt(e)}"></ha-icon>
                        <span class="care-row-title">${Yt(this._hass,e)}</span>
                        <span class="care-row-status">${this.careTasks.statusText(e,t)}</span>
                    </div>
                    ${a}
                </div>
                ${hn(this._hass,e,this._snoozeMenuRow===e.key,t,{snooze:t=>this.snooze(e,t),snoozeUntil:t=>this.snoozeUntil(e,t),skip:()=>this.skip(e)})}
                ${n?Z`
                    ${this.renderMoistureBar(e)}
                    ${this.renderProgress(e)}
                    ${this.renderSubLine(e)}
                    ${e.texts.map(e=>Z`<div class="care-text">${e}</div>`)}
                `:q}
            </div>`}renderHint(e){return null===e?Z`<div class="care-hint">${xt(this._hass,"care_needs_plant")}</div>`:null===e.todo_list?Z`<div class="care-hint">${xt(this._hass,"care_no_list")}</div>`:q}renderError(){return this.careTasks.careError?Z`<div class="care-hint">${xt(this._hass,"care_error")}</div>`:q}renderAllGood(e,t){return null===e||null===e.todo_list||this.careTasks.careError||!function(e){return e.every(e=>null===e.alert)}(t)?q:Z`
            <div class="care-all-good">
                <ha-icon .icon="${"mdi:check-circle-outline"}"></ha-icon>
                <span>${xt(this._hass,"care_all_good")}</span>
            </div>`}renderBody(e){const t=this.careTasks.care;if(void 0===t)return this.renderError();const n=Ft(this._hass),a=this.careTasks.rows(e,n),s=Ge(this.config?.show_care),i=this.config?.show_tasks??!0,r=a.filter(e=>_t(e.key)?i:s.has(e.key));return Z`
            <div class="care-body">
                <div class="care-rows">
                    ${this.renderAllGood(t,r)}
                    ${r.map(e=>this.renderRow(e,n))}
                    ${this.renderHint(t)}
                    ${this.renderError()}
                </div>
            </div>`}willUpdate(){this.config&&this._hass&&!this.stateObj&&(this.careTasks.closeDialogs(),this._careDialogOpen=!1,this._imageDialogOpen=!1)}render(){if(!this.config||!this._hass)return Z``;if(!this.stateObj)return Z`
                <hui-warning>
                ${this._hass.localize("ui.panel.lovelace.warning.entity_not_found",{entity:this.config.entity})}
                </hui-warning>
              `;const e=this.stateObj,t=this.config.hide_species??!1,n=this.config.hide_image??!1,a="compact"===Qe(this.config.display_type)||n?"":"card-margin-top";return Z`
            <ha-card class="${a}">
            ${qn({hass:this._hass,stateObj:e,displayType:Qe(this.config.display_type),hideImage:n,hideSpecies:t,name:this.config.name,imageUrl:this._resolvedImageUrl,badges:Z`${Fn(this)}${Un(this)}`,imageLightbox:An(n,this._resolvedImageUrl),onImageClick:()=>this.openImageDialog(),onClick:()=>kn(this,e.entity_id)})}
            <div class="divider"></div>
            ${this.renderBody(e)}
            </ha-card>
            ${this.careTasks.renderConfirmDialog()}
            ${this._careDialogOpen?this.renderCareDialog():Z``}
            ${this._imageDialogOpen?this.renderImageDialog():Z``}
            `}static get styles(){return[pe,fe,_e]}}Vn([ge()],Qn.prototype,"_hass",void 0),Vn([ge()],Qn.prototype,"config",void 0),Vn([ge()],Qn.prototype,"unfoldByDefault",void 0),Vn([ge()],Qn.prototype,"flipped",void 0),Vn([ge()],Qn.prototype,"_snoozeMenuRow",void 0),Vn([ge()],Qn.prototype,"_careDialogOpen",void 0),Vn([ge()],Qn.prototype,"_imageDialogOpen",void 0),Vn([ge()],Qn.prototype,"_careDialogFields",void 0),Vn([ge()],Qn.prototype,"_careDialogTitle",void 0),customElements.get(zt)||customElements.define(zt,Qn);const Yn=i`
:host {
  display: block;
}
ha-card {
  padding-bottom: 8px;
}
.card-header {
  display: flex;
  align-items: baseline;
  gap: 12px;
}
.card-header .name {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.agenda-summary {
  flex: none;
  font-size: 14px;
  letter-spacing: normal;
  color: var(--secondary-text-color);
}
.agenda-summary b {
  font-weight: 500;
  color: var(--error-color, #db4437);
}
.agenda-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding: 0 16px 12px;
}
.agenda-chip {
  font: inherit;
  font-size: 13px;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  height: 32px;
  padding: 0 12px;
  border-radius: 8px;
  border: 1px solid var(--outline-color, var(--divider-color));
  background: none;
  color: var(--primary-text-color);
  cursor: pointer;
}
.agenda-chip ha-icon {
  --mdc-icon-size: 18px;
}
.agenda-chip[aria-pressed="true"] {
  background: rgba(var(--rgb-primary-color, 3, 169, 244), 0.15);
  border-color: var(--primary-color);
}
.agenda-group + .agenda-group {
  border-top: 1px solid var(--divider-color);
}
.agenda-group-head {
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 36px;
  padding: 4px 16px 0;
  font-weight: 500;
  color: var(--secondary-text-color);
}
.agenda-count {
  font-weight: 400;
}
.agenda-spacer {
  flex: 1;
}
.agenda-rows {
  display: grid;
  grid-template-columns: 1fr;
  gap: 4px 16px;
  padding: 0 8px 8px;
}
.agenda-body {
  container-type: inline-size;
}
@container (min-width: 620px) {
  .agenda-rows {
    grid-template-columns: 1fr 1fr;
  }
}
.agenda-item {
  min-width: 0;
}
.agenda-row {
  display: flex;
  align-items: center;
  gap: 12px;
  min-height: 48px;
  padding: 4px 8px;
  border-radius: 8px;
}
.agenda-row.alert {
  background: rgba(var(--rgb-error-color, 219, 68, 55), 0.12);
}
.agenda-thumb {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  object-fit: cover;
  flex: none;
  cursor: pointer;
}
.agenda-thumb.placeholder {
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--secondary-background-color);
  color: var(--secondary-text-color);
}
.agenda-text {
  flex: 1;
  min-width: 0;
  cursor: pointer;
}
.agenda-what,
.agenda-when {
  display: flex;
  align-items: center;
  gap: 4px;
  white-space: nowrap;
  overflow: hidden;
}
.agenda-what {
  color: var(--primary-text-color);
}
.agenda-what ha-icon {
  --mdc-icon-size: 18px;
  color: var(--state-icon-color, var(--secondary-text-color));
  flex: none;
}
.agenda-plant {
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
}
.agenda-when {
  color: var(--secondary-text-color);
  font-size: 0.9em;
}
.agenda-when .predicted {
  font-style: italic;
}
.agenda-row.alert .agenda-what ha-icon,
.agenda-row.alert .agenda-when {
  color: var(--error-color, #db4437);
}
.agenda-row.alert.warning {
  background: rgba(var(--rgb-warning-color, 255, 166, 0), 0.12);
}
.agenda-row.alert.warning .agenda-what ha-icon,
.agenda-row.alert.warning .agenda-when {
  color: var(--warning-color, #ffa600);
}
.agenda-tag {
  font-size: 0.8em;
  border: 1px solid currentColor;
  border-radius: 8px;
  padding: 0 5px;
}
.agenda-item .care-snooze-menu {
  padding: 0 8px 4px;
}
.agenda-empty {
  padding: 8px 16px 16px;
  text-align: center;
  color: var(--secondary-text-color);
}
.agenda-empty ha-icon {
  color: var(--success-color, #43a047);
}
.agenda-later,
.agenda-completed {
  padding: 8px 16px 4px;
  border-top: 1px solid var(--divider-color);
  color: var(--secondary-text-color);
}
.agenda-completed ha-icon {
  --mdc-icon-size: 18px;
  color: var(--success-color, #43a047);
}
.agenda-completed-item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 4px 0 0 8px;
}
.agenda-completed-item ha-icon {
  color: var(--secondary-text-color);
}
`,Kn=["due","area"],Jn=["today","tomorrow","week"];function Xn(e,t){const n=t.entities[e];return void 0===n?null:n.area_id?n.area_id:n.device_id?t.devices[n.device_id]?.area_id??null:null}function ea(e){return Ge(e,ye)}function ta(e){return _t(e.key)?ye.length:ye.indexOf(e.key)}function na(e){return _t(e.key)&&null!==e.done?`${e.key}|${[...e.done.uids].sort().join(",")}`:null}function aa(e,t){return e.days!==t.days?e.days-t.days:ta(e.row)!==ta(t.row)?ta(e.row)-ta(t.row):e.name.localeCompare(t.name)}function sa(e,t){const n=e.row.task?.plants??[],a=n.indexOf(e.plant.plant),s=n.indexOf(t.plant.plant);return-1!==a&&-1!==s&&a!==s?a-s:e.plant.name.localeCompare(t.plant.name)}function ia(e,t){const n=[...e].sort(sa),{plant:a,row:s}=n[0],i=gt(s,t);return null===i?null:{plant:a.plant,name:a.name,names:n.map(e=>e.plant.name),area:a.area,row:s,days:i}}function ra(e,t){return e.filter(e=>e.days>t)}function oa(e,t){return{near:e.filter(e=>e.days<=t),later:ra(e,t)}}const la=[...ye,"task"];function ca(e){return _t(e.row.key)?"task":e.row.key}function da(e){const t=[...new Set(e.map(e=>e.area??""))],n=la.filter(t=>e.some(e=>ca(e)===t));return{areas:t.length>1?t:[],kinds:n}}var ua=function(e,t,n,a){var s,i=arguments.length,r=i<3?t:null===a?a=Object.getOwnPropertyDescriptor(t,n):a;if("object"==typeof Reflect&&"function"==typeof Reflect.decorate)r=Reflect.decorate(e,t,n,a);else for(var o=e.length-1;o>=0;o--)(s=e[o])&&(r=(i<3?s(r):i>3?s(t,n,r):s(t,n))||r);return i>3&&r&&Object.defineProperty(t,n,r),r};const ha="Flower care agenda";function ga(e){return function(e){if(void 0!==e.group_by&&!Kn.includes(e.group_by))throw new Error(`Unknown group_by "${e.group_by}"; use one of: ${Kn.join(", ")}`);if(void 0!==e.days&&(!Number.isInteger(e.days)||e.days<1))throw new Error(`days must be a whole number of at least 1, not "${e.days}"`);ea(e.show_care)}(e),e}window.customCards=window.customCards||[],window.customCards.some(e=>e.type===Ct)||window.customCards.push({type:Ct,name:xt({language:Dn()},"agenda_card_name"),preview:!0,description:"Care tasks of all plants in an area, sorted by due date, for https://github.com/Olen/homeassistant-plant",documentationURL:Et});class pa extends le{constructor(){super(...arguments),this.filterArea=null,this.filterCare=null,this.showLater=!1,this.showCompleted=!1,this.snoozeMenu=null,this.careByPlant=new Map,this.plantInfoListeners=new Map,this.pictureSource=new Map,this.pictureUrl=new Map,this.todo=new Zt(ha,()=>this.requestUpdate()),this.dialog=new Gt(this),this.midnight=new Vt(this),this.plants=[]}set hass(e){if(this._hass=e,this.midnight.setTimeZone(e.config.time_zone),this.config){this.plants=(t=Object.keys(e.states),n=this.registry(),a=this.config,t.filter(e=>e.startsWith("plant.")&&function(e,t,n){const a=t.entities[e]?.labels??[];if(n.exclude_label&&a.includes(n.exclude_label))return!1;if(n.label&&!a.includes(n.label))return!1;const s=Xn(e,t);return!(n.area&&s!==n.area||n.floor&&(null===s?null:t.areas[s]?.floor_id??null)!==n.floor)}(e,n,a))),this.watchPlants();for(const t of this.plants)qt.refresh(e,t,ha),this.trackPicture(t);this.syncTodo()}var t,n,a}connectedCallback(){if(super.connectedCallback(),this.watchPlants(),this._hass)for(const e of this.plants)qt.refresh(this._hass,e,ha);this.syncTodo()}disconnectedCallback(){super.disconnectedCallback();for(const e of[...this.plantInfoListeners.keys()])this.unwatchPlant(e);this.todo.close()}watchPlants(){if(this.isConnected){for(const e of[...this.plantInfoListeners.keys()])this.plants.includes(e)||this.unwatchPlant(e);for(const e of this.plants)this.plantInfoListeners.has(e)||this.watchPlant(e)}}watchPlant(e){const t=t=>{void 0!==t.result&&(this.careByPlant.set(e,t.result.care??null),this.syncTodo(),this.requestUpdate())};this.plantInfoListeners.set(e,t),qt.listen(e,t)}unwatchPlant(e){const t=this.plantInfoListeners.get(e);void 0!==t&&(this.plantInfoListeners.delete(e),this.careByPlant.delete(e),qt.unlisten(e,t))}registry(){return{entities:this._hass.entities,devices:this._hass.devices,areas:this._hass.areas}}syncTodo(){if(!this.isConnected||!this._hass)return;const e=new Set;for(const t of this.plants){const n=this.careByPlant.get(t)?.todo_list;n&&e.add(n)}this.todo.sync(this._hass,e)}trackPicture(e){const t=this._hass.states[e]?.attributes.entity_picture;this.pictureSource.has(e)&&this.pictureSource.get(e)===t||(this.pictureSource.set(e,t),Cn(this._hass,t,t=>{this.pictureUrl.set(e,t),this.requestUpdate()}))}static getConfigForm(){const e=Dn(),t=ye.map(t=>({value:ve(t),label:xt({language:e},`care_row_${t}`)}));return{schema:[{name:"title",selector:{text:{}}},{type:"expandable",name:"",title:xt({language:e},"settings_scope"),schema:[{name:"area",selector:{area:{}}},{name:"floor",selector:{floor:{}}},{name:"label",selector:{label:{}}},{name:"exclude_label",selector:{label:{}}}]},{type:"expandable",name:"",title:xt({language:e},"settings_appearance"),schema:[{name:"group_by",selector:{select:{options:[{value:"due",label:xt({language:e},"settings_group_by_due")},{value:"area",label:xt({language:e},"settings_group_by_area")}]}}},{name:"days",selector:{number:{min:1,max:60,mode:"box"}}},{name:"show_care",selector:{select:{multiple:!0,options:t}}},{name:"show_predictions",default:!0,selector:{boolean:{}}},{name:"show_tasks",default:!0,selector:{boolean:{}}},{name:"show_filters",selector:{boolean:{}}}]}],assertConfig:ga,computeLabel:t=>({area:xt({language:e},"settings_area"),floor:xt({language:e},"settings_floor"),label:xt({language:e},"settings_label"),exclude_label:xt({language:e},"settings_exclude_label"),group_by:xt({language:e},"settings_group_by"),days:xt({language:e},"settings_days"),show_care:xt({language:e},"settings_show_care_info"),show_predictions:xt({language:e},"settings_show_predictions"),show_tasks:xt({language:e},"settings_show_tasks"),show_filters:xt({language:e},"settings_show_filters")}[t.name])}}static getStubConfig(){return{group_by:"due",days:7}}setConfig(e){this.config=ga(e)}getCardSize(){return 6}getGridOptions(){return{columns:12,min_columns:6,rows:"auto"}}horizon(){return this.config?.days??7}groupBy(){return this.config?.group_by??"due"}areaName(e){return null===e||""===e?xt(this._hass,"agenda_no_area"):this._hass.areas[e]?.name??e}cardTitle(){return this.config?.title?this.config.title:this.config?.area?this.areaName(this.config.area):this.config?.floor?this._hass.floors[this.config.floor]?.name??this.config.floor:xt(this._hass,"agenda_title_default")}careInput(e){const t=this._hass.states[e];if(!t||!this.careByPlant.has(e))return null;const n=this.careByPlant.get(e)??null,a=n?.todo_list??null,s=qe(n,this._hass.states);return{plantEntityId:e,attributes:t.attributes,care:n,items:null===a?[]:this.todo.items(a),lastDone:s.lastDone,nextWatering:s.nextWatering,readings:{}}}plantRows(e){const t=this.registry(),n=[];for(const a of this.plants){const s=this.careInput(a);if(null===s)continue;const i=[...ht(s,e),...yt(s,e)];n.push({plant:a,name:this.plantName(a),area:Xn(a,t),rows:i})}return n}plantsCompletedToday(e){const t=[];for(const n of this.plants){const a=this.careInput(n);null!==a&&t.push({plant:n,name:this.plantName(n),completed:bt(a,e)})}return t}plantName(e){return Mn(this._hass,this._hass.states[e])}listOf(e){const t=this.careByPlant.get(e.plant)?.todo_list;if(!t)throw new Error(`No to-do list for ${e.plant}`);return t}isSensorTask(e){const t=this.careByPlant.get(e.plant);return"sensor"===t?.modes[e.row.key]&&"prediction"!==e.row.status.kind}waterAll(e){for(const t of e)Xt(this._hass,this.listOf(t),t.row,ha)}snooze(e,t){tn(this._hass,this.listOf(e),e.row,t,ha),this.snoozeMenu=null}snoozeUntil(e,t){nn(this._hass,this.listOf(e),e.row,t,ha),this.snoozeMenu=null}skip(e){an(this._hass,this.listOf(e),e.row,ha),this.snoozeMenu=null}toggleFilterArea(e){this.filterArea=this.filterArea===e?null:e}toggleFilterCare(e){this.filterCare=this.filterCare===e?null:e}renderThumb(e){const t=this.pictureUrl.get(e.plant),n=()=>kn(this,e.plant);return t?Z`<img class="agenda-thumb" src="${t}" alt="" aria-hidden="true" @click="${n}">`:Z`<div class="agenda-thumb placeholder" aria-hidden="true" @click="${n}"><ha-icon .icon="${"mdi:flower"}"></ha-icon></div>`}renderWhen(e,t){const n=!this.config?.area&&"area"!==this.groupBy(),a="prediction"===e.row.status.kind;return Z`
            <div class="agenda-when">
                <span class="${a?"predicted":""}">${Kt(this._hass,e.row,t)}</span>
                ${this.isSensorTask(e)?Z`<span class="agenda-tag">${xt(this._hass,"agenda_sensor")}</span>`:q}
                ${n?Z`<span>· ${this.areaName(e.area)}</span>`:q}
            </div>`}renderTask(e,t){const n=`${e.plant}:${e.row.key}`,a=dn(this._hass,e.row,{toggleSnoozeMenu:()=>{this.snoozeMenu=this.snoozeMenu===n?null:n},pressDone:()=>Jt(this._hass,this.dialog,this.listOf(e),e.plant,e.row,ha)});return Z`
            <div class="agenda-item">
                <div class="agenda-row ${et(e.row)}">
                    ${this.renderThumb(e)}
                    <div class="agenda-text" role="button" tabindex="0"
                        @click="${()=>kn(this,e.plant)}" @keydown="${cn(()=>kn(this,e.plant))}">
                        <div class="agenda-what">
                            <ha-icon .icon="${Qt(e.row)}"></ha-icon>
                            <span class="agenda-plant">${e.names.join(", ")}</span>
                            <span>· ${Yt(this._hass,e.row)}</span>
                        </div>
                        ${this.renderWhen(e,t)}
                    </div>
                    ${a}
                </div>
                ${hn(this._hass,e.row,this.snoozeMenu===n,t,{snooze:t=>this.snooze(e,t),snoozeUntil:t=>this.snoozeUntil(e,t),skip:()=>this.skip(e)})}
            </div>`}renderBulk(e){const t=e.tasks.filter(e=>"water"===e.row.key&&null!==e.row.done&&!e.row.done.sensor&&e.days<=0);return"area"!==this.groupBy()&&"today"!==e.key||t.length<2?q:Z`
            <ha-button size="s" appearance="outlined" @click="${()=>this.waterAll(t)}">
                ${kt(this._hass,"agenda_water_all",{n:t.length})}
            </ha-button>`}groupLabel(e){return"area"===this.groupBy()?this.areaName(e.key):xt(this._hass,`agenda_group_${e.key}`)}renderGroup(e,t){return Z`
            <div class="agenda-group">
                <div class="agenda-group-head">
                    <span>${this.groupLabel(e)}</span>
                    <span class="agenda-count">${e.tasks.length}</span>
                    <span class="agenda-spacer"></span>
                    ${this.renderBulk(e)}
                </div>
                <div class="agenda-rows">${e.tasks.map(e=>this.renderTask(e,t))}</div>
            </div>`}renderFilters(e){if(!this.config?.show_filters)return q;const{areas:t,kinds:n}=da(e);return t.sort((e,t)=>this.areaName(e).localeCompare(this.areaName(t))),Z`
            <div class="agenda-chips">
                ${t.map(e=>Z`
                    <button class="agenda-chip" aria-pressed="${this.filterArea===e}" @click="${()=>this.toggleFilterArea(e)}">
                        ${this.areaName(e)}
                    </button>`)}
                ${n.map(e=>Z`
                    <button class="agenda-chip" aria-pressed="${this.filterCare===e}" @click="${()=>this.toggleFilterCare(e)}">
                        <ha-icon .icon="${"task"===e?jt:Ut[e]}"></ha-icon>${xt(this._hass,"task"===e?"agenda_tasks":`care_row_${e}`)}
                    </button>`)}
            </div>`}filtered(e){return function(e,t,n){if(!n)return e;const a=da(e),s=null!==t.area&&a.areas.includes(t.area)?t.area:null,i=null!==t.care&&a.kinds.includes(t.care)?t.care:null;return e.filter(e=>!(null!==s&&(e.area??"")!==s||null!==i&&ca(e)!==i))}(e,{area:this.filterArea,care:this.filterCare},this.config?.show_filters??!1)}renderSummary(e){const t=function(e,t){const n=e.filter(e=>e.days<=t&&"prediction"!==e.row.status.kind);return{todo:n.length,overdue:n.filter(e=>e.days<0).length}}(e,this.horizon());return Z`
            <span class="agenda-summary">
                ${kt(this._hass,"agenda_summary",{n:t.todo})}
                ${t.overdue>0?Z` · <b>${kt(this._hass,"agenda_summary_overdue",{n:t.overdue})}</b>`:q}
            </span>`}completedTitle(e){return null!==e.summary?e.summary:xt(this._hass,`care_row_${e.key}`)}renderCompleted(e){return 0===e.length?q:Z`
            <div class="agenda-completed">
                <div>
                    <ha-icon .icon="${"mdi:check"}"></ha-icon>
                    ${kt(this._hass,"agenda_completed_today",{n:e.length})} ·
                    <ha-button size="s" appearance="plain" @click="${()=>{this.showCompleted=!this.showCompleted}}">
                        ${xt(this._hass,this.showCompleted?"agenda_hide":"agenda_show")}
                    </ha-button>
                </div>
                ${this.showCompleted?e.map(e=>Z`
                    <div class="agenda-completed-item">
                        <ha-icon .icon="${_t(e.key)?jt:Ut[e.key]}"></ha-icon>
                        <span>${e.names.join(", ")} · ${this.completedTitle(e)}</span>
                    </div>`):q}
            </div>`}render(){if(!this.config||!this._hass)return Z``;const e=Ft(this._hass),t=function(e,t,n,a,s){const i=[],r=new Map;for(const s of e)for(const e of s.rows){if(!(_t(e.key)?a:t.has(e.key)))continue;if("prediction"===e.status.kind&&!n)continue;const o=na(e);null===o?i.push({plant:s,row:e}):r.set(o,[...r.get(o)??[],{plant:s,row:e}])}const o=[];for(const e of[...i.map(e=>[e]),...r.values()]){const t=ia(e,s);null!==t&&o.push(t)}return o.sort(aa)}(this.plantRows(e),ea(this.config.show_care),this.config.show_predictions??!0,this.config.show_tasks??!0,e),n=this.filtered(t),a=this.showLater?Number.MAX_SAFE_INTEGER:this.horizon(),s="area"===this.groupBy()?function(e,t,n){const{near:a,later:s}=oa(e,t),i=new Map;for(const e of a){const t=e.area??"",n=i.get(t)??[];n.push(e),i.set(t,n)}const r=[...i.keys()].filter(e=>""!==e);return r.sort((e,t)=>n(e).localeCompare(n(t))),{groups:(i.has("")?[...r,""]:r).map(e=>({key:e,tasks:i.get(e)})),later:s}}(n,a,e=>this.areaName(e)):function(e,t){const{near:n,later:a}=oa(e,t),s=[];for(const e of Jn){const t=n.filter(t=>{return((n=t.days)<=0?"today":1===n?"tomorrow":"week")===e;var n});t.length>0&&s.push({key:e,tasks:t})}return{groups:s,later:a}}(n,a),i=ra(n,this.horizon()),r=function(e,t,n){const a=new Map;for(const s of e)for(const e of s.completed){if(!(_t(e.key)?n:t.has(e.key)))continue;const i=a.get(e.id);void 0===i?a.set(e.id,{id:e.id,key:e.key,summary:e.summary,plant:s.plant,names:[s.name]}):i.names.push(s.name)}return[...a.values()]}(this.plantsCompletedToday(e),ea(this.config.show_care),this.config.show_tasks??!0);return Z`
            <ha-card>
                <h1 class="card-header">
                    <span class="name">${this.cardTitle()}</span>
                    ${this.renderSummary(n)}
                </h1>
                ${this.renderFilters(t)}
                <div class="agenda-body">
                    ${s.groups.map(t=>this.renderGroup(t,e))}
                </div>
                ${0===s.groups.length?Z`
                    <div class="agenda-empty">
                        <ha-icon .icon="${"mdi:leaf"}"></ha-icon>
                        <div>${kt(this._hass,"agenda_empty",{n:this.horizon()})}</div>
                    </div>`:q}
                ${i.length>0?Z`
                    <div class="agenda-later">
                        ${kt(this._hass,"agenda_later",{n:i.length})} ·
                        <ha-button size="s" appearance="plain" @click="${()=>{this.showLater=!this.showLater}}">
                            ${xt(this._hass,this.showLater?"agenda_hide":"agenda_show")}
                        </ha-button>
                    </div>`:q}
                ${this.renderCompleted(r)}
            </ha-card>
            ${this.dialog.render(this._hass)}
        `}static get styles(){return[_e,Yn]}}ua([ge()],pa.prototype,"_hass",void 0),ua([ge()],pa.prototype,"config",void 0),ua([ge()],pa.prototype,"filterArea",void 0),ua([ge()],pa.prototype,"filterCare",void 0),ua([ge()],pa.prototype,"showLater",void 0),ua([ge()],pa.prototype,"showCompleted",void 0),ua([ge()],pa.prototype,"snoozeMenu",void 0),customElements.get(Ct)||customElements.define(Ct,pa);var _a=function(e,t,n,a){var s,i=arguments.length,r=i<3?t:null===a?a=Object.getOwnPropertyDescriptor(t,n):a;if("object"==typeof Reflect&&"function"==typeof Reflect.decorate)r=Reflect.decorate(e,t,n,a);else for(var o=e.length-1;o>=0;o--)(s=e[o])&&(r=(i<3?s(r):i>3?s(t,n,r):s(t,n))||r);return i>3&&r&&Object.defineProperty(t,n,r),r};console.info("%c FLOWER-CARD %c 2026.12.2","color: cyan; background: black; font-weight: bold;","color: darkblue; background: white; font-weight: bold;");window.customCards=window.customCards||[],window.customCards.some(e=>e.type===Dt)||window.customCards.push({type:Dt,name:xt({language:Dn()},"card_name"),preview:!0,description:"Custom flower card for https://github.com/Olen/homeassistant-plant",documentationURL:Mt,getEntitySuggestion:(e,t)=>"plant"!==t.split(".")[0]?null:[{label:xt(e,"settings_full"),config:{type:`custom:${Dt}`,entity:t}},{label:xt(e,"settings_compact"),config:{type:`custom:${Dt}`,entity:t,display_type:pn.Compact}}]});class ma extends le{constructor(){super(...arguments),this._careDialogOpen=!1,this._careDialogFields=[],this._careDialogTitle="",this._imageDialogOpen=!1,this.previousFetchDate=0,this.ownPlantInfo={result:{}}}get plantinfo(){return void 0===this.careTasks?this.ownPlantInfo:{result:this.careTasks.plantInfo??{}}}set hass(e){this._hass=e,this.careTasks?.update(e,this.config?.entity),this.stateObj=this.config?.entity?e.states[this.config.entity]:void 0;const t=this.stateObj?.attributes.entity_picture;t!==this._lastEntityPicture&&(this._lastEntityPicture=t,this._resolveEntityPicture(e,t)),void 0===this.careTasks&&Date.now()>this.previousFetchDate+1e3&&(this.previousFetchDate=Date.now(),this.get_data(e).then(()=>{this.requestUpdate()}))}_resolveEntityPicture(e,t){Cn(e,t,e=>{this._resolvedImageUrl=e,this.requestUpdate()})}static getConfigForm(){const e=Dn();return{schema:[{name:"entity",required:!0,selector:{entity:{domain:"plant"}}},{name:"name",selector:{entity_name:{}},context:{entity:"entity"}},{name:"battery_sensor",selector:{entity:{domain:"sensor",device_class:"battery"}}},...Sn(),{type:"expandable",name:"",title:xt({language:e},"settings_bars"),schema:[{name:"show_bars",selector:{select:{multiple:!0,options:Tt(e)}}}]},{type:"expandable",name:"",title:xt({language:e},"settings_care_info"),schema:[{name:"show_care",selector:{select:{multiple:!0,options:It(e)}}},{name:"show_next_care",selector:{boolean:{}}}]},{type:"expandable",name:"",title:xt({language:e},"settings_appearance"),schema:[{name:"display_type",selector:{select:{options:[{value:"full",label:xt({language:e},"settings_full")},{value:"compact",label:xt({language:e},"settings_compact")}]}}},{name:"hide_species",selector:{boolean:{}}},{name:"hide_image",selector:{boolean:{}}},{name:"hide_units",selector:{boolean:{}}},{name:"show_limits",selector:{boolean:{}}}]}],assertConfig:e=>Nn(e.extra_bars),computeLabel:t=>({display_type:xt({language:e},"settings_display_type"),battery_sensor:xt({language:e},"settings_battery_sensor"),battery_warn_level:xt({language:e},"settings_battery_warn_level"),battery_ok_level:xt({language:e},"settings_battery_ok_level"),show_bars:xt({language:e},"settings_show_bars"),show_care:xt({language:e},"settings_show_care_info"),show_next_care:xt({language:e},"settings_show_next_care"),hide_species:xt({language:e},"settings_hide_species"),hide_image:xt({language:e},"settings_hide_image"),hide_units:xt({language:e},"settings_hide_units"),show_limits:xt({language:e},"settings_show_limits")}[t.name])}}static getStubConfig(e){const t=e=>"object"==typeof e&&null!==e&&"entity_id"in e&&"string"==typeof e.entity_id&&e.entity_id.startsWith("plant.");let n=[];try{n=Object.values(e.states).filter(t)}catch(e){console.info(`Unable to get ha-data: ${e}`)}return{entity:n.length>0?n[0].entity_id:"plant.my_plant",battery_sensor:"sensor.myflower_battery",show_bars:Nt}}setConfig(e){if(!e.entity)throw new Error("You need to define an entity");Nn(e.extra_bars),this.config=e,this.syncCareTasks()}syncCareTasks(){const e=!0===this.config?.show_next_care;e&&void 0===this.careTasks?(this.careTasks=new sn(this,"Flower card",1e3),this._hass&&this.careTasks.update(this._hass,this.config?.entity)):e||void 0===this.careTasks||(this.careTasks.dispose(),this.careTasks=void 0)}openCareDialog(e){const{open:t,fields:n,title:a}=Ln(e,$t(this._hass));this._careDialogFields=n,this._careDialogTitle=a,this._careDialogOpen=t}_closeCareDialog(){this._careDialogOpen=!1}renderCareDialog(){const e=this.config?.entity,t=e?this._hass?.states[e]?.attributes:void 0;return On(this._hass,t,this._careDialogFields,this._careDialogTitle,()=>this._closeCareDialog())}openImageDialog(){this._imageDialogOpen=!0}_closeImageDialog(){this._imageDialogOpen=!1}renderImageDialog(){const e=this.stateObj?Mn(this._hass,this.stateObj,this.config?.name):"";return Wn(this._resolvedImageUrl,e,()=>this._closeImageDialog())}willUpdate(){this.config&&this._hass&&!this.stateObj&&(this._careDialogOpen=!1,this._imageDialogOpen=!1,this.careTasks?.closeDialogs())}render(){if(!this.config||!this._hass)return Z``;if(!this.stateObj)return Z`
                <hui-warning>
                ${this._hass.localize("ui.panel.lovelace.warning.entity_not_found",{entity:this.config.entity})}
                </hui-warning>
              `;const e=this.stateObj,t=this.config.hide_species??!1,n=this.config.hide_image??!1,a=An(n,this._resolvedImageUrl),s=this.config.display_type===pn.Compact||n?"":"card-margin-top";return Z`
            <ha-card class="${s}">
            ${qn({hass:this._hass,stateObj:e,displayType:this.config.display_type,hideImage:n,hideSpecies:t,name:this.config.name,imageUrl:this._resolvedImageUrl,badges:Z`${Fn(this)}${Un(this)}`,imageLightbox:a,onImageClick:()=>this.openImageDialog(),onClick:()=>kn(this,e.entity_id)})}
            <div class="divider"></div>
            ${(e=>{const t={},n=e.config?.show_bars||Nt;if(e.plantinfo&&e.plantinfo.result){const a=e.plantinfo.result;for(const s of n)if(a[s])try{const{max:n,min:i,current:r,icon:o,sensor:l}=a[s],c=e._hass.states[l];if(!c)continue;const d=Number.isNaN(xn(c))?"":Bn(e,c),u=c?.attributes?.unit_of_measurement||a[s].unit_of_measurement||"",h={max:Number(n),min:Number(i)};t[s]={name:s,current:Number(r),limits:h,icon:String(o),sensor:String(l),unit_of_measurement:String(u),display_state:d}}catch(e){console.warn(`Flower card: Error processing ${s}:`,e)}}const a=function(e,t,n,a){const s={};return e.forEach((e,i)=>{const r=t[e.entity],o=r?xn(r):NaN,l={name:`extra_bar_${i}`,label:e.name??(r?a(r):e.entity),current:o,limits:{min:e.min??0,max:e.max??100},icon:e.icon??r?.attributes.icon??"mdi:gauge",sensor:e.entity,unit_of_measurement:r?.attributes.unit_of_measurement??"",display_state:r&&!Number.isNaN(o)?n(r):""};s[l.name]=l}),s}(e.config?.extra_bars??[],e._hass.states,t=>Bn(e,t),t=>Mn(e._hass,t));return Zn(e,{...t,...a})})(this)}
            ${this.renderNextCare(e)}
            ${(e=>{const t=e.config;if(!t)return Z``;const n=t.entity,a=n?e._hass.states[n]?.attributes:void 0,s=Tn(a,t.show_care,$t(e._hass));return 0===s.length?Z``:Z`
        <div class="care-info">
            ${In(s)}
        </div>
    `})(this)}
            </ha-card>
            ${void 0===this.careTasks?q:this.careTasks.renderConfirmDialog()}
            ${this._careDialogOpen?this.renderCareDialog():Z``}
            ${this._imageDialogOpen?this.renderImageDialog():Z``}
            `}renderNextCareItem(e,t,n){return Z`
            <div class="next-care-item ${et(t)}">
                <ha-icon .icon="${Qt(t)}"></ha-icon>
                <span>${Yt(this._hass,t)}: ${e.statusText(t,n)}</span>
                ${null===t.done?q:Z`
                    <ha-button size="s" appearance="${ln(t.done)}" @click="${()=>e.pressDone(t)}">
                        ${xt(this._hass,"care_done")}
                    </ha-button>`}
            </div>`}renderNextCare(e){const t=this.careTasks;if(void 0===t||void 0===t.care)return q;const n=Ft(this._hass),a=function(e,t){const n=[];for(const a of e){if(!_t(a.key)&&!we(a.key))continue;const e=gt(a,t);null!==e&&n.push({row:a,days:e})}return n.sort((e,t)=>e.days-t.days),n.slice(0,2).map(e=>e.row)}(t.rows(e,n),n);return 0===a.length?q:Z`<div class="next-care">${a.map(e=>this.renderNextCareItem(t,e,n))}</div>`}async get_data(e){try{this.ownPlantInfo=await e.callWS({type:"plant/get_info",entity_id:this.config?.entity})}catch(e){console.warn(`Flower card: Failed to fetch data for ${this.config?.entity}:`,e),this.ownPlantInfo&&this.ownPlantInfo.result&&0!==Object.keys(this.ownPlantInfo.result).length||(this.ownPlantInfo={result:{}})}}getCardSize(){return 5}getGridOptions(){return{columns:12,min_columns:6,rows:"auto"}}static get styles(){return[pe,_e,me]}}_a([he()],ma.prototype,"_hass",void 0),_a([he()],ma.prototype,"config",void 0),_a([ge()],ma.prototype,"_careDialogOpen",void 0),_a([ge()],ma.prototype,"_careDialogFields",void 0),_a([ge()],ma.prototype,"_careDialogTitle",void 0),_a([ge()],ma.prototype,"_imageDialogOpen",void 0),customElements.get(Dt)||customElements.define(Dt,ma)})();