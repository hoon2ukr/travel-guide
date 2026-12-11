/*!
 * 세계 여행 백서 — 제휴·수익화 중앙 설정 (config/affiliate-config.js)
 *
 * 이 파일 하나로 제휴 사업자 6곳(Agoda, Booking.com, Trip.com, Klook, Airalo, Holafly)과
 * 자체 디지털 상품 판매처(Gumroad)를 관리한다. 사이트 코드는 이 파일의 값만 읽는다.
 *
 * ── 기본 상태: 전부 꺼짐 ────────────────────────────────────────────────
 *  - 모든 사업자는 enabled:false 다. 이 상태에서는 어떤 링크에도 제휴 ID가 붙지 않고,
 *    사이트는 일반 안내 링크(제휴 아님)만 낸다. Gumroad 상품은 꺼져 있으면 "Coming Soon"만 보인다.
 *    (2026-12-08: Gumroad 자체 상품 4종 공개 완료 → providers.gumroad.enabled:true, 상품 url 입력)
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
    updated: '2026-12-11',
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
        id: 'maldives-couple-2027',
        title: 'Maldives Couple Travel Guide 2027',
        price: 4.9, priceLabel: '$4.90', url: 'https://hooniverse67.gumroad.com/l/maldives-couple-guide',
        desc: {
          ko: '커플 여행자를 위한 몰디브 여행 가이드 2027년판입니다.',
          en: 'A Maldives travel guide for couples, 2027 edition.',
          zh: '面向情侣的马尔代夫旅行指南2027年版。'
        }
      },
      {
        id: 'ai-prompts-50',
        title: '50 Copy-Paste AI Prompts',
        price: 3.9, priceLabel: '$3.90', url: 'https://hooniverse67.gumroad.com/l/ai-prompts-50',
        desc: {
          ko: '복사해서 바로 붙여 쓰는 AI 프롬프트 50개 모음입니다.',
          en: 'A set of 50 AI prompts you can copy and paste as they are.',
          zh: '50条可直接复制粘贴使用的AI提示词合集。'
        }
      },
      {
        id: 'korea-survival-2026',
        title: '2026 Korea Travel Survival Kit',
        price: 2.9, priceLabel: '$2.90', url: 'https://hooniverse67.gumroad.com/l/korea-travel-survival-kit',
        desc: {
          ko: '2026년 한국 여행을 위한 생존 키트입니다.',
          en: 'A 2026 survival kit for travel in Korea.',
          zh: '2026年韩国旅行生存指南。'
        }
      },
      {
        id: 'maafushi-budget',
        title: 'Maafushi Maldives Budget Blueprint 2026',
        price: 0, priceLabel: '$0+', url: 'https://hooniverse67.gumroad.com/l/maafushi-budget-blueprint',
        desc: {
          ko: '몰디브 로컬 섬 마푸시의 예산 여행 청사진입니다. 가격은 $0부터이며 낼 금액을 직접 정합니다(Gumroad 방식).',
          en: 'A budget-travel blueprint for Maafushi, a Maldivian local island. The price starts at $0 and you choose what to pay (Gumroad pay-what-you-want).',
          zh: '马尔代夫当地岛屿马富希的预算旅行蓝图。价格$0起，付款金额由您自行决定（Gumroad自选价格）。'
        }
      },
      {
        id: 'kuala-lumpur-field-guide-2026',
        title: 'Kuala Lumpur: A Field Guide to the City 2026',
        price: 6.9, priceLabel: '$6.90', url: 'https://hooniverse67.gumroad.com/l/kuala-lumpur-field-guide-2026',
        desc: {
          ko: '쿠알라룸푸르 시내 가이드 49쪽. 공항에서 시내까지 네 가지 방법, 네 개 지구 비교, 한 달 살기 동선, 먹거리 해설.',
          en: 'A 49-page field guide to Kuala Lumpur: four ways in from KLIA, four districts compared, a one-month plan and a menu decoder.',
          zh: '49页的吉隆坡市区指南。从机场进城的四种方式、四个街区对比、一个月居住路线与美食解说。'
        }
      },
      {
        id: 'maafushi-budget-calculator-2026',
        title: 'Maldives on a Budget: Maafushi 5-Night Calculator',
        price: 4.9, priceLabel: '$4.90', url: 'https://hooniverse67.gumroad.com/l/maafushi-budget-calculator-2026',
        desc: {
          ko: '엑셀 5시트 계산기. 서비스료 10%와 GST 17%, 그린택스, 스피드보트, 데이패스, 투어를 USD·KRW·MYR·MVR로 계산합니다.',
          en: 'A five-sheet Excel workbook: the 10% service charge and 17% GST, green tax, speedboat, day passes and tours, in USD, KRW, MYR and MVR.',
          zh: 'Excel五表计算器：10%服务费与17%GST、绿色税、快艇、日票与行程，按USD·KRW·MYR·MVR换算。'
        }
      },
      {
        id: 'malaysia-relocation-master-guide-2026',
        title: 'Malaysia Relocation Master Guide 2026',
        price: 14.0, priceLabel: '$14.00', url: 'https://hooniverse67.gumroad.com/l/malaysia-relocation-master-guide-2026',
        desc: {
          ko: '말레이시아 이주 가이드 61쪽. MM2H·PVIP·취업비자, KL 다섯 지구 월세, 임대·매매, 학교, 병원, 생활비까지 2026년 수치로 정리했습니다.',
          en: 'A 61-page relocation guide: MM2H, PVIP and work passes, five KL districts by rent, renting and buying, schools, hospitals and real monthly budgets, on 2026 figures.',
          zh: '61页的马来西亚移居指南：MM2H、PVIP与工作签证、吉隆坡五个街区租金、租买、学校、医院与生活费用，全部按2026年数据整理。'
        }
      },
      {
        id: 'malaysia-relocation-kl-bundle',
        title: 'Malaysia Relocation + KL Field Guide Bundle',
        price: 24.0, priceLabel: '$24.00', url: 'https://hooniverse67.gumroad.com/l/malaysia-relocation-kl-field-guide-bundle',
        desc: {
          ko: '이주 가이드 61쪽과 KL 시내 가이드 49쪽, 마푸시 계산기를 한 번에. 따로 사는 것보다 쌉니다.',
          en: 'The 61-page relocation guide, the 49-page KL field guide and the Maafushi calculator in one download, cheaper than buying them separately.',
          zh: '61页移居指南、49页吉隆坡市区指南与马富希计算器一次下载，比单买更便宜。'
        }
      },
      {
        id: 'kl-maafushi-travel-bundle',
        title: 'The Two-City Starter Pack: KL Guide + Maafushi Calculator',
        price: 9.9, priceLabel: '$9.90', url: 'https://hooniverse67.gumroad.com/l/kl-maafushi-travel-bundle-2026',
        desc: {
          ko: '쿠알라룸푸르 일주일과 몰디브 로컬 섬 5박을 함께 준비하는 묶음. 시내 가이드와 예산 계산기.',
          en: 'For a week in Kuala Lumpur followed by five nights on a Maldivian local island: the city guide and the budget calculator together.',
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
