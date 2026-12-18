/*!
 * 세계 여행 백서 — 제휴·수익화 중앙 설정 (config/affiliate-config.js)
 *
 * 이 파일 하나로 제휴 사업자 6곳(Agoda, Booking.com, Trip.com, Klook, Airalo, Holafly)과
 * 자체 디지털 상품 판매처(Gumroad)를 관리한다. 사이트 코드는 이 파일의 값만 읽는다.
 *
 * ── 현재 상태 (2026-12-19) ──────────────────────────────────────────────
 *  - Klook(enabled:true, aid 147123)과 Amazon(enabled:true, tag honestrev0303-20)만 켜져 있다.
 *    나머지 사업자(Booking·Agoda·Trip.com·Airalo·Holafly)는 꺼져 있어 일반 링크로 나간다
 *    (Trip.com은 심사 중, Involve Asia는 거절).
 *  - 숙소(Booking.com)는 이 파일이 아니라 Stay22 스크립트가 맡는다: index.html <head>에 설치된
 *    letmeallez.js(Lift)가 숙소 표의 Booking.com 링크를 Stay22 링크로 바꾼다(AID hoon2ukr).
 *    클룩 링크는 Stay22가 건드리지 않아 aid 147123이 그대로 유지된다(Stay22 지원 OTA에 Klook 없음).
 *    도시별 클룩 호텔 목적지 페이지는 config/klook-hotel-map.json 에 있다.
 *  - Gumroad(자체 상품 15종)는 providers.gumroad.enabled:true 이고 상품 url 이 공개 주소다.
 *
 * ── 제휴를 켜는 순서 (사업자별) ─────────────────────────────────────────
 *  1) 해당 제휴 프로그램에 가입하고 "승인" 메일/화면을 확인한다. 승인 전에는 켜지 않는다.
 *  2) 승인 화면에서 받은 값을 넣는다.
 *       · 파라미터 방식 : id 에 제휴 ID, param 에 그 사업자가 안내한 파라미터 이름
 *                        (아래 param 기본값은 일반적으로 알려진 이름이므로, 대시보드 안내와 같은지 꼭 대조)
 *       · 링크 템플릿   : 사업자가 준 전체 추적 링크를 linkTemplate 에 넣고, 사이트 링크가 들어갈 자리에
 *                        {url}(주소 인코딩) 또는 {rawUrl}(원문)을 쓴다. 자리표시자가 없는 고정 링크는
 *                        그 사업자를 쓰는 모든 링크를 한 주소로 보내므로, 홈페이지 배너용으로만 쓴다.
 *  3) enabled 를 true 로 바꾼다. enabled:true 여도 id 와 linkTemplate 이 모두 비어 있으면 켜지지 않는다.
 *
 * ── 켜지면 자동으로 되는 것 ─────────────────────────────────────────────
 *  - 해당 링크의 rel 이 "sponsored nofollow noopener noreferrer" 가 된다(꺼진 링크는 "noopener noreferrer").
 *  - 숙소 표 아래에 "제휴 링크가 있다"는 안내 문구가 나온다.
 *  - 제휴 고지 페이지(affiliate-disclosure/)의 상태 표가 "적용 중"으로 바뀐다.
 *    (정적 HTML 문구는 build_site_pages_step6_1208.py 를 다시 돌리면 같이 갱신된다.)
 *
 * ── Gumroad(자체 상품) ──────────────────────────────────────────────────
 *  - 제휴가 아니라 운영자 본인 상품이므로 rel 에 sponsored 를 붙이지 않는다.
 *  - 상품은 providers.gumroad.enabled === true 이고, 그 상품의 url 이 Gumroad 공개 주소일 때만
 *    "보러 가기" 링크가 열린다. 둘 중 하나라도 없으면 "Coming Soon" 이다(깨진 결제 버튼 없음).
 *
 * 이 파일은 브라우저(window.TravelAffiliate)와 Node(require) 양쪽에서 읽힌다.
 */
(function (root) {
  'use strict';

  var REL_PLAIN = 'noopener noreferrer';
  var REL_SPONSORED = 'sponsored nofollow noopener noreferrer';

  var config = {
    updated: '2026-12-19',
    disclosurePath: 'affiliate-disclosure/',

    providers: {
      booking: {
        label: 'Booking.com', kind: 'affiliate', enabled: false,
        id: '', param: 'aid', extraParams: {}, linkTemplate: '',
        plainUrl: 'https://www.booking.com/'
      },
      agoda: {
        label: 'Agoda', kind: 'affiliate', enabled: false,
        id: '', param: 'cid', extraParams: {}, linkTemplate: '',
        plainUrl: 'https://www.agoda.com/'
      },
      trip: {
        label: 'Trip.com', kind: 'affiliate', enabled: false,
        id: '', param: 'Allianceid', extraParams: { SID: '' }, linkTemplate: '',
        plainUrl: 'https://www.trip.com/'
      },
      klook: {
        label: 'Klook', kind: 'affiliate', enabled: true,
        id: '147123', param: 'aid', extraParams: {}, linkTemplate: '',
        plainUrl: 'https://www.klook.com/'
      },
      amazon: {
        label: 'Amazon', kind: 'affiliate', enabled: true,
        id: 'honestrev0303-20', param: 'tag', extraParams: {}, linkTemplate: '',
        plainUrl: 'https://www.amazon.com/'
      },
      airalo: {
        label: 'Airalo', kind: 'affiliate', enabled: false,
        id: '', param: '', extraParams: {}, linkTemplate: '',
        plainUrl: 'https://www.airalo.com/'
      },
      holafly: {
        label: 'Holafly', kind: 'affiliate', enabled: false,
        id: '', param: '', extraParams: {}, linkTemplate: '',
        plainUrl: 'https://esim.holafly.com/'
      },
      gumroad: {
        label: 'Gumroad', kind: 'own', enabled: true,
        storeUrl: 'https://hooniverse67.gumroad.com', plainUrl: 'https://gumroad.com/'
      }
    },

    /* Gumroad 자체 상품(2026-12-08 공개 완료). url 이 비어 있으면 Coming Soon. priceLabel 은 표시용 가격. */
    products: [
      {
        id: 'travel-ai-starter-bundle',
        title: 'Travel & AI Starter Bundle',
        price: 7.9, priceLabel: '$7.90', url: 'https://hooniverse67.gumroad.com/l/travel-ai-starter-bundle',
        desc: {
          ko: '네 권을 한 값에: 실비 영수증이 붙은 몰디브, 예산형 마푸시, 앱 때문에 헤매지 않는 한국, AI 프롬프트 50개. 원하는 형식으로 받습니다.',
          en: 'Four guides for one price: the Maldives with real receipts, Maafushi on a budget, Korea without the app confusion, and fifty AI prompts.',
          zh: '四本指南一份价钱：附实付票据的马尔代夫、预算版马富希、不再被应用困扰的韩国，以及50条AI提示词。'
        }
      },
      {
        id: 'maldives-couple-2027',
        title: 'Maldives Couple Travel Guide 2027',
        price: 4.9, priceLabel: '$4.90', url: 'https://hooniverse67.gumroad.com/l/maldives-couple-guide',
        desc: {
          ko: '2인 5박을 약 US$1,600에: 로컬 섬 숙소, 리조트 데이패스, 피해야 할 방 번호, 영수증 그대로.',
          en: 'Five nights of Maldives for two at about US$1,600 — local-island rooms, resort day passes, room numbers to avoid and every receipt kept.',
          zh: '两人五晚马尔代夫约1,600美元——本地岛住宿、度假村日票、要避开的房号与全部实付票据。'
        }
      },
      {
        id: 'kuala-lumpur-arrival-kit-2027',
        title: 'Kuala Lumpur Arrival Kit 2027',
        price: 4.9, priceLabel: '$4.90', url: 'https://hooniverse67.gumroad.com/l/kuala-lumpur-arrival-kit-2027',
        desc: {
          ko: 'KL 이주 첫 90일: 비자별 자본금 비교, 지역별 월세, 3.5개월 보증금, 외국인 요금표. 링깃 기준.',
          en: 'The first 90 days of moving to KL: visas compared by capital locked, district rents, the 3.5-month deposit and the foreigner price list.',
          zh: '移居吉隆坡的前90天：按资金门槛比较签证、区域租金、3.5个月押金与外国人价目。'
        }
      },
      {
        id: 'claude-code-weekend-kit',
        title: 'Claude Code Weekend Kit 2027',
        price: 3.9, priceLabel: '$3.90', url: 'https://hooniverse67.gumroad.com/l/claude-code-weekend-kit',
        desc: {
          ko: '주말 이틀, 9시간, 파일 5개로 진짜 웹사이트 하나. 코드 없이 Cloudflare Pages에 무료로 올리고 일요일 밤 폰으로 엽니다.',
          en: 'One real website in one weekend, without learning to code: nine hours, five files, published free on Cloudflare Pages.',
          zh: '一个周末做出一个真实网站，无需学编程：九小时、五个文件，免费发布到Cloudflare Pages。'
        }
      },
      {
        id: 'ai-prompts-50',
        title: '50 Copy-Paste AI Prompts',
        price: 3.9, priceLabel: '$3.90', url: 'https://hooniverse67.gumroad.com/l/ai-prompts-50',
        desc: {
          ko: '그대로 보낼 수 있는 결과를 만드는 프롬프트 50개. 상황과 요령을 붙였고, 6가지 워크플로와 2026 모델 가이드도 함께.',
          en: 'Fifty prompts that produce work you can send, each with the situation and a pro tip, plus six multi-step workflows.',
          zh: '50条能直接产出可用成果的提示词，附适用场景与高手提示，另有6个多步工作流。'
        }
      },
      {
        id: 'korea-survival-2026',
        title: '2026 Korea Travel Survival Kit',
        price: 2.9, priceLabel: '$2.90', url: 'https://hooniverse67.gumroad.com/l/korea-travel-survival-kit',
        desc: {
          ko: '한국 첫 여행에 필요한 다섯 앱, 교통카드, 식당 규칙, 30문장. 도착하는 순서 그대로 정리했습니다.',
          en: 'The five apps to install before you land, the transit card, restaurant rules and thirty phrases — in the order you need them.',
          zh: '落地前必装的五个应用、交通卡、餐厅规矩与30句实用语——按需要的顺序排列。'
        }
      },
      {
        id: 'couple-budget-2027',
        title: '2027 Couple Travel Budget Planner',
        price: 2.9, priceLabel: '$2.90', url: 'https://hooniverse67.gumroad.com/l/2027-couple-travel-budget-planner',
        desc: {
          ko: '8개국 숨은 호텔 세금과 12개 예산 항목, 한 번의 이체로 끝나는 커플 정산, 엑셀·구글시트·Numbers에서 작동하는 9탭 계산기.',
          en: 'Eight countries of hidden hotel taxes, twelve budget lines, a couple split that ends in one transfer, and a nine-tab calculator.',
          zh: '八国的酒店隐藏税费、十二条预算线、收尾只需一次转账的情侣分摊，以及九标签计算器。'
        }
      },
      {
        id: 'maafushi-budget',
        title: 'Maafushi Maldives Budget Blueprint 2026',
        price: 0, priceLabel: '$0+', url: 'https://hooniverse67.gumroad.com/l/maafushi-budget-blueprint',
        desc: {
          ko: '몰디브 예산판 요약본: 두 개의 몰디브 가격표, 4단계 플레이북, 데이패스 비교, 그리고 모든 계산서가 28.7% 더 붙는 이유.',
          en: 'The short version of the Maldives on a budget: the two-Maldives price table, the four-step playbook, the day-pass comparison.',
          zh: '预算版马尔代夫精简读本：两种马尔代夫价格表、四步打法、日票对比。'
        }
      },
      {
        id: 'kuala-lumpur-field-guide-2026',
        title: 'Kuala Lumpur: A Field Guide to the City 2026',
        price: 6.9, priceLabel: '$6.90', url: 'https://hooniverse67.gumroad.com/l/kuala-lumpur-field-guide-2026',
        desc: {
          ko: '쿠알라룸푸르 49쪽 시내 가이드. 공항에서 시내까지 네 가지 방법의 문 앞 기준 요금, 네 개 지구 비교, 한 달 살기 동선, 먹거리 해설.',
          en: 'A 49-page field guide to Kuala Lumpur: four ways in from KLIA priced door to door, four districts compared, a one-month plan.',
          zh: '49页的吉隆坡市区指南。从机场进城的四种方式（门到门价格）、四个街区对比、一个月居住路线。'
        }
      },
      {
        id: 'maafushi-budget-calculator-2026',
        title: 'Maldives on a Budget: Maafushi 5-Night Calculator',
        price: 4.9, priceLabel: '$4.90', url: 'https://hooniverse67.gumroad.com/l/maafushi-budget-calculator-2026',
        desc: {
          ko: '몰디브 예산을 계산하는 엑셀 5시트. 서비스료 10%와 GST 17%, 그린택스, 스피드보트, 데이패스, 투어를 USD·KRW·MYR·MVR 네 통화로.',
          en: 'A five-sheet Excel workbook: the 10% service charge and 17% GST, green tax, speedboat, day passes and tours, in four currencies.',
          zh: 'Excel五个工作表：10%服务费与17%GST、绿色税、快艇、日票与行程，支持四种货币。'
        }
      },
      {
        id: 'malaysia-relocation-master-guide-2026',
        title: 'Malaysia Relocation Master Guide 2026',
        price: 14.0, priceLabel: '$14.00', url: 'https://hooniverse67.gumroad.com/l/malaysia-relocation-master-guide-2026',
        desc: {
          ko: '말레이시아 이주 63쪽(2026년 12월 전면개정판 v5). MM2H·PVIP·취업비자 조건과 비용, KL 다섯 지구 월세, 임대·매매, 학교·병원, 실제 생활비를 2026년 수치로. 한 번 사면 이후 개정판은 무료.',
          en: 'A 63-page relocation guide, revised in December 2026 (v5): MM2H, PVIP and work passes with 2026 costs, five KL districts by rent, renting and buying, schools, hospitals. Later editions are free.',
          zh: '63页的马来西亚移居指南，2026年12月全面修订（v5）：MM2H、PVIP与工作签证的2026年条件与费用、五个街区租金、学校、医院与生活费用。后续修订版免费。'
        }
      },
      {
        id: 'malaysia-2027-budget-checklist',
        title: 'Malaysia 2027 Budget & Relocation Template',
        price: 7.9, priceLabel: '$7.90', url: 'https://hooniverse67.gumroad.com/l/malaysia-2027-budget-checklist',
        desc: {
          ko: 'KL 입주·보증금 계산기, 9가지 생활비 예산 추적, 7개 지역 콘도 비교, 50개 도착 체크리스트를 담은 엑셀 5시트(수식 217개). 한글·영문 워크북과 2쪽 출력용 체크리스트가 함께 들어갑니다.',
          en: 'Five live-formula Excel sheets for Kuala Lumpur: a move-in and deposit calculator, a monthly budget tracker for nine profiles, seven neighbourhoods compared and a 50-item arrival checklist — EN + KR workbooks.',
          zh: '面向吉隆坡的5个实时公式Excel工作表：入住与押金计算器、9种画像的月度预算追踪、7个街区公寓对比与50项抵达清单——含韩英双语工作簿。'
        }
      },
      {
        id: 'malaysia-relocation-2027-template-bundle',
        title: 'Malaysia Relocation Master Guide + 2027 Budget & Relocation Template Bundle',
        price: 19.9, priceLabel: '$19.90', url: 'https://hooniverse67.gumroad.com/l/malaysia-relocation-2027-template-bundle',
        desc: {
          ko: '이민 가이드 63쪽(v5)과 2027 예산·정착 템플릿(엑셀 5시트·체크리스트)을 한 번에. 따로 사면 $21.90인 것을 $19.90에 판매합니다.',
          en: 'The 63-page relocation guide (v5) and the 2027 budget workbook — five Excel sheets, seven neighbourhoods and a 50-item checklist — in one download (list US$21.90).',
          zh: '63页移居指南（v5）与2027预算·定居模板（5个工作表Excel、7个街区对比、50项清单）一次下载，单买US$21.90。'
        }
      },
      {
        id: 'malaysia-relocation-kl-bundle',
        title: 'Malaysia Relocation + KL Field Guide Bundle',
        price: 21.9, priceLabel: '$21.90', url: 'https://hooniverse67.gumroad.com/l/malaysia-relocation-kl-field-guide-bundle',
        desc: {
          ko: '이주 가이드 63쪽과 KL 시내 가이드 49쪽, 마푸시 계산기를 한 번에. 따로 사는 것보다 쌉니다(정가 $25.80).',
          en: 'The 63-page relocation guide, the 49-page KL field guide and the Maafushi calculator in one download (list US$25.80).',
          zh: '63页移居指南、49页吉隆坡市区指南与马富希计算器一次下载（原价US$25.80）。'
        }
      },
      {
        id: 'kl-maafushi-travel-bundle',
        title: 'The Two-City Starter Pack: KL Guide + Maafushi Calculator',
        price: 9.9, priceLabel: '$9.90', url: 'https://hooniverse67.gumroad.com/l/kl-maafushi-travel-bundle-2026',
        desc: {
          ko: '쿠알라룸푸르 일주일과 몰디브 로컬 섬 5박을 함께 준비하는 묶음. 시내 가이드 49쪽과 예산 계산기.',
          en: 'For a week in Kuala Lumpur followed by five nights on a Maldivian local island: the city guide and the budget calculator.',
          zh: '为吉隆坡一周加马尔代夫本地岛5晚准备：市区指南与预算计算器组合。'
        }
      }
    ]
  };

  /* ---------- 검증 ---------- */
  function isHttps(u) { return typeof u === 'string' && /^https:\/\//i.test(u); }
  function validId(s) { return typeof s === 'string' && /^[A-Za-z0-9_.:\-]{1,64}$/.test(s); }
  function validParam(s) { return typeof s === 'string' && /^[A-Za-z][A-Za-z0-9_]{0,31}$/.test(s); }
  function validTemplate(t) { return isHttps(t); }
  function gumroadUrlOk(u) {
    return typeof u === 'string' && (/^https:\/\/([a-z0-9-]+\.)?gumroad\.com\/\S+$/i.test(u) || /^https:\/\/gum\.co\/\S+$/i.test(u));
  }

  /* 제휴가 실제로 켜졌는가: enabled:true 이면서 템플릿 또는 (ID+파라미터)가 유효할 때만 */
  function isLive(key) {
    var p = config.providers[key];
    if (!p || p.kind !== 'affiliate' || p.enabled !== true) return false;
    return validTemplate(p.linkTemplate) || (validId(p.id) && validParam(p.param));
  }

  function anyLive() {
    return Object.keys(config.providers).some(isLive);
  }

  /* 일반 주소를 넘기면 {href, rel, sponsored} 를 돌려준다. 꺼져 있거나 어긋나면 항상 일반 링크. */
  function link(key, plainUrl) {
    var plain = { href: plainUrl, rel: REL_PLAIN, sponsored: false };
    try {
      if (typeof plainUrl !== 'string' || !/^https?:\/\//i.test(plainUrl)) return plain;
      if (!isLive(key)) return plain;
      var p = config.providers[key], href;
      if (validTemplate(p.linkTemplate)) {
        href = p.linkTemplate.split('{url}').join(encodeURIComponent(plainUrl)).split('{rawUrl}').join(plainUrl);
      } else {
        var u = new URL(plainUrl);
        u.searchParams.set(p.param, p.id);
        var ex = p.extraParams || {};
        Object.keys(ex).forEach(function (k) {
          if (validParam(k) && ex[k] !== '' && ex[k] != null) u.searchParams.set(k, String(ex[k]));
        });
        href = u.toString();
      }
      if (!isHttps(href)) return plain;
      return { href: href, rel: REL_SPONSORED, sponsored: true };
    } catch (e) {
      return plain;
    }
  }

  /* 사업자 상태 목록(제휴 고지 페이지용) */
  function statusList() {
    return Object.keys(config.providers).map(function (k) {
      var p = config.providers[k];
      if (p.kind === 'own') {
        var any = products().some(function (x) { return x.state === 'available'; });
        return { key: k, label: p.label, kind: 'own', live: any };
      }
      return { key: k, label: p.label, kind: 'affiliate', live: isLive(k) };
    });
  }

  /* 상품 목록. Gumroad 가 켜져 있고 공개 주소가 유효할 때만 available */
  function products() {
    var g = config.providers.gumroad;
    var on = !!(g && g.enabled === true);
    return config.products.map(function (p) {
      var ok = on && gumroadUrlOk(p.url);
      return {
        id: p.id, title: p.title, price: p.price, priceLabel: p.priceLabel, desc: p.desc,
        state: ok ? 'available' : 'soon', url: ok ? p.url : ''
      };
    });
  }

  function t(obj, lang) {
    if (!obj) return '';
    return obj[lang] || obj.en || obj.ko || '';
  }

  var api = {
    config: config,
    REL_PLAIN: REL_PLAIN, REL_SPONSORED: REL_SPONSORED,
    isLive: isLive, anyLive: anyLive, link: link,
    statusList: statusList, products: products, t: t,
    gumroadUrlOk: gumroadUrlOk
  };

  root.TravelAffiliate = api;
  if (typeof module === 'object' && module && module.exports) module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
