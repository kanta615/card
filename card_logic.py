# -*- coding: utf-8 -*-
# =============================================
# card_logic.py
# 更新日: 2026-11-29
# 変更履歴:
#   2026-11-29 v8.2 食費を「食品購入費」と「外食」に分ける（1回だけ food_split_v1）：今までの食費はすべて食品購入費に（区分名の変更と
#                   同じ。ルール・手動の区分も移る）。外食はルールで後から仕訳ける。食費は「合算枠」（共同枠で sum=True）になり、
#                   分析（月間・年間・過去比較・AI・カレンダー）はこれまでどおり食費で合算して見る。合算枠の予算は入っている区分の
#                   予算の合計（比率は 食品購入費 32％、外食 5％）。月ごとに食費へ入れた目標は食費（合算枠）に残す。
#                   food_per_meal・food_amount は食費（合算枠）全体で数える（food_cats）。
#   2026-11-29 v8.1 月間分析の「月間」の評価（usage_verdict）：利用額が月間目標以下なら good、超えたら bad と超えた額。
#                   month_plain が verdict を返す（請求額との比較の代わりに、月間の利用額で評価する）。
#   2026-11-26 v8.0 カードの明細にも「分析に加えるか」（現金と同じ考え方）。加えない明細の id は settings["no_analysis"]。
#                   分析で使うデータは analysis_data() の1か所で作る：ふだんは「加えない」カードの明細を外したもの、
#                   include_all=True なら「加えない」カードの明細と現金タブだけの現金も入れた、全部の支払い。
#                   in_analysis()・set_in_analysis()（現金なら update_cash で加える／加えないを切り替える）。
#                   取り込み直しで置き換わった明細は「加えない」を引き継ぐ。明細を外したら印も外す。
#   2026-11-23 v7.9 達成率の色帯で 93〜100％ をレッドからブラウン（#8B5A2B）に変更。レッドは101％以上（禁止エリア）だけにする。
#                   色は画面に出す％（四捨五入）で決める（100.3％が「100％」なのに赤、を防ぐ）。
#   2026-10-10 v0.1 新規作成。プレビュー v1.0（card_monitor_preview.html）の JS の Logic を Python へ移植。
#                   店名の正規化、仕分け（手動修正 > 画面で追加したルール > 追加ルール > 初期ルール）、
#                   置き換え方式の取込計画、分割払いの支払月按分、目標・繰越・週の区切り、
#                   達成率・残り・バーの色と理想ライン、重要タグ、区分名の変更をここに一本化。
#   2026-10-11 v0.2 設定タブの変更（目標・繰越・重要タグ・週の始まり・分析科目・区分・表示）を
#                   update_settings() に集約。入力の確かめ（最重要は重要以上など）もここで行う。
#   2026-10-11 v0.3 表示の初期値を「light」（シルバー系）に。古いデータの「auto」も light として扱う。
#   2026-10-11 v0.4 支払の予定（支払日ごとの金額、次回支払）と、先月・昨年との比較を追加。
#                   支払日：楽天は末日締め・翌月27日、イオンは10日締め・翌月2日。土日なら翌月曜にずらす（祝日は未対応）。
#   2026-10-11 v0.5 カレンダーは「利用日ごとの利用額」を出す方針に変更（daily_usage を追加）。
#                   月ナビは支払の予定月まで広げるのをやめ、利用のある月〜今月に戻した。
#   2026-10-11 v0.6 区分に「ドラッグストア」「保険」を追加（既存のデータにも1回だけ追加）。
#                   カレンダーの金額の色分け（1万円超・2万円超）の判定 day_level() を追加。
#   2026-10-11 v0.7 締め日ごとの集計 billing()（楽天：1日〜末日、イオン：11日〜翌月10日）と、
#                   食費1回分 food_per_meal()（過去60日の食費 ÷ 60日 ÷ 3回）を追加。
#   2026-10-11 v0.8 楽天e-NAVIの明細CSVに対応。置き換える期間は1回払いの利用日だけで決め、
#                   分割払い（購入日が昔）は同じ購入だけを入れ替える。分割払いの1回目の支払月を明細から読む（first_pay）。
#                   締め日ごとの集計に、その支払日に払う分割払いの分を足すようにした。
#                   e-NAVIで増えた本人分のルール E01〜E06 を追加（保険3本・オプテージ・電気・ガス）。
#                   「エネクスライフサービスデンキ」が「ライフ」（食費）に当たらないよう、ライフより上に置く。
#   2026-10-11 v0.9 区分「Amazon」を追加し、アマゾンのルール（R18）を Amazon に。区分「医療」を「医療費」に改名。
#                   区分の並びを指定の順に変更し、明細タブ・ルールタブの区分の並びをこの順に固定（金額順をやめた）。
#                   既存のデータにも1回だけ反映する。イオンの「ご利用明細」CSV（meisai202609.csv）の形式判定を追加。
#   2026-10-11 v1.0 クリップボード（e-NAVIの明細ページのコピー）からの取込に対応（plan_import に reader を渡せるようにした）。
#                   分割払いは「同じ利用日・店名・回数」を同じ購入とみなす。ページのコピーの分割払い（支払総額が無い）は、
#                   すでにある分割払い（CSVで取り込んだもの）を上書きしない。
#   2026-11-17 v7.8 月間分析の「月間」に、カードごとの利用額（by_card：楽天JCB・楽天VISA・イオン、現金は使ったときだけ）と、
#                   先月・昨年の利用額（cmp）を付ける。
#   2026-11-15 v7.7 「あと○円/日」の残り日数は、今日を含めた月末までの日数（ヘッダーの「残り○日」と同じ）にした。遅れの日数は
#                   理想ラインだけに使う。「あと○円/日」を出すのは、月間・食費・消耗品費だけ（PER_DAY_UNITS）。
#   2026-11-15 v7.6 ページの「金額調整あり」の明細は、返金としてマイナスで数える（田島さんの指示）。ただしページの「お支払い金額」と
#                   照らして、プラスで数えたときにだけ合う場合はプラスに戻す（2026年10月27日払いの ¥795 は、請求書PDFでもプラスで請求されていた）。
#                   お支払い金額の無いページでは、すでに同じ明細がプラスで入っていればそれに合わせる。
#   2026-11-15 v7.5 ページの「お支払い予定金額」を、照合で一覧の合計と比べる（compare_statement の pay_total・app_total・diff）。
#                   ページの返金（金額調整あり＝マイナス）が、CSVで取り込んだキャンセルの明細と同じなら二重に足さない。
#   2026-11-14 v7.4 現金の手入力（現金タブ）：add_cash・update_cash・delete_cash・cash_list。「分析に加える」現金は card="cash" の明細として
#                   data.txns に入れ（明細・カレンダー・分析・ルール・印刷の対象）、区分は手動の区分（data.manual）で持つ。「加えない」現金は
#                   settings["cash_hidden"] に置き、現金タブでだけ見る。現金は支払の予定・請求額・取込には入れない。表示名は CARD_NAMES。
#   2026-11-10 v7.3 データの遅れを4日 → 6日に（DATA_LAG_DAYS）。理想ライン・「あと○円/日」・月間分析の説明の文が6日で計算される。
#   2026-11-06 v7.2 カードを3枚に：楽天JCB（内部の名前は今までの rakuten のまま）・楽天VISA（rakuten_visa）・イオン。
#                   楽天VISA は楽天JCBと同じ決まり（末日締め・27日払い・e-NAVIの形式）。card_kind() で「楽天の仲間か、イオンか」を見分ける。
#                   置き換え・照合・請求額はカードごとなので、VISA を取り込んでも JCB の明細は外れない。
#   2026-11-04 v7.1 分割払いの月々の支払額は、その請求のご利用月（支払月の1か月前）に数える。11月27日払いの分は10月のご利用として
#                   数える（1回払いを利用日で数えるのと合わせる）。月々の行の date はご利用月の日付、支払日は pay_date・pay_ym に持つ。
#   2026-11-04 v7.0 1回払いの支払月は、決まり（楽天：ご利用月の翌月、イオン：10日締め）より前にはしない。締めのあとのご利用が
#                   前の支払月のページに一時的に載っていても、その支払月には入れない（11/1のご利用が11月27日払いに入っていた）。
#                   すでにそうなっている明細も、起動したときに1回だけ直す（fp_fix_v1）。
#   2026-11-03 v6.9 NEW は「今回と前回の取り込み（確定）で新しく増えた明細」に変更。取り込みを確定するたびに、その回の日時を
#                   new_batches に残し（直近2回）、明細の imported_at がそのどちらかなら NEW。これより前の明細は NEW にしない。
#   2026-11-03 v6.8 データは4日ほど遅れて入るので、理想ラインと「あと○円/日」を DATA_LAG_DAYS（4日）遅らせて数える（lag_day）。
#                   取り込み直しで同じ明細を置き換えたときは、最初に取り込んだ日時（imported_at）を引き継ぐ。
#                   取り込んだ日が今日か昨日の明細を「NEW」とする is_new()。
#   2026-11-01 v6.7 取込タブの一覧のはじめの支払月 default_statement_ym()：1回払いの入っているいちばん新しい支払月
#                   （月が替わった直後に、まだ空の「締め前」の支払月を開かないように）。
#   2026-10-31 v6.6 印刷タブの「クレジット月間分析表」用 print_month_data()：月の概要・科目別の達成状況・勘定科目別の利用額・
#                   注目の明細・総括（タイトルとコメント）を、すべてここで計算して渡す。
#   2026-10-27 v6.5 明細タブの「注目」（問題のある明細に手で付ける印）set_flag()。明細のidごとに設定 flags に残す。
#   2026-10-25 v6.4 分析の並び（ダッシュボード・月間・年間分析）を「食費・消耗品費・嗜好品費・コスメ・電化製品家具費・衣料・通信費・保険・
#                   交際費・医療費・光熱費・旅費交通費」に並べ替える（既存のデータにも1回だけ。analysis_v6）。
#   2026-10-25 v6.3 勘定科目別の利用額（月間分析の一番下）：設定タブの区分の順（共同枠はまとめて1つ）に並べ、目標額と超過額を付ける（by_unit_targets）。
#   2026-10-24 v6.2 電化製品家具費を消耗品費の共同枠から外して独立させた（既存のデータにも1回だけ。内訳のブロックもやめる）。
#   2026-10-24 v6.1 照合で、ページの1回払いがいちばん多く入る支払月（best_ym）を返す（イオンの一覧を、そのページの支払月に切り替えるため）。
#   2026-10-24 v6.0 ページによって店名の後ろが切れて出る（ヤマダストア－ニシノミヤ／…ニシノミヤテン）ので、日付・金額が同じで
#                   片方の店名がもう片方の頭の部分と同じなら同じ明細とみなす（_same_shop）。取込では、アプリにある長い店名にそろえて
#                   二重に足さない。照合も同じ見分け方で突き合わせる。
#   2026-10-24 v5.9 前の版でイオンのページのコピー・スキャンに付いた支払月の記録を、起動時に1回だけ外す（10日締めの決まりに戻す）。
#   2026-10-24 v5.8 イオンの明細ページは締め日（10日）をまたいで複数の支払月の明細が並ぶので、ページから支払月を決めるのは楽天だけにした。
#                   イオンの照合は、支払月で区切らず、ページに出ている期間（最初の日〜最後の日）のアプリの明細と突き合わせる。
#   2026-10-24 v5.7 見出しの無いページのコピーでも、見分けた支払月と「○回目」から分割払いの1回目の支払月を出す（_first_from_k）。
#   2026-10-24 v5.6 ページのコピーの分割払い（「5回目」など）から分かる1回目の支払月が、アプリの同じ分割払いの記録と違うときは、
#                   取込でページに合わせて直す（inst_fix）。照合でも分割払いを突き合わせる（inst_missing・inst_shift）。
#   2026-10-23 v5.5 ページのコピー・スキャンに支払月の見出し（「2026年11月27日お支払い分」）が無いときは、ページの1回払いの
#                   多くが入る支払月を、そのページの支払月とみなす（一覧の部分だけをコピーしたときも、月末の利用が正しい支払月に入る）。
#   2026-10-23 v5.4 取り込むときに、ページ・CSVでの並び順（seq）を明細ごとに残し、取込タブの一覧はその順に並べる
#                   （同じ日の明細の並びもページと同じになる）。照合の結果から明細を外す delete_txn()。照合の組に明細のidを付ける。
#   2026-10-23 v5.3 ページのコピー（支払月の見出しあり）は、そのページにある1回払いを、そのページの支払月に移す
#                   （アプリで別の支払月に入っていた同じ明細も、置き換えてページの支払月にする）。
#   2026-10-23 v5.2 検索・照合で、小さいカナと大きいカナ（ッとツ など）を同じ文字として扱う（e-NAVIの半角カナには小さい字が無いため）。
#                   照合で、日付と金額が同じで店名が少しだけ違う組を「店名の読み違いらしい組」（suspect）として出す。
#                   ページにあってアプリの一覧に無い明細が、アプリでは別の支払月に入っていれば、その支払月（other_ym）を添える。
#   2026-10-23 v5.1 取込タブの「ページと照合」compare_statement()：カード会社のページのコピーと、アプリの一覧（支払月）を
#                   1件ずつ突き合わせ、ページにあってアプリに無い明細・アプリにあってページに無い明細を出す（取り込みはしない）。
#   2026-10-23 v5.0 ページのコピー（「2026年11月27日お支払い分」の見出しがあるもの）の1回払いに、そのページの支払月を
#                   first_pay として残す。月末の利用（9/30のオプテージなど）が、前の月の請求に数えられていたため。
#   2026-10-23 v4.9 取込タブ用 statement_rows()：カードごと・支払月ごとに、カード会社の明細ページと同じ並びの一覧
#                   （1回払いは利用日の新しい順、分割払いは下にまとめて、その月の支払額も合計に入れる）。
#   2026-10-23 v4.8 カレンダーの「スーパー買い物」food_days_avg()：🛒の出た日（食費を使った日）の食費の合計 ÷ その日数。
#   2026-10-23 v4.7 明細タブ用 month_ledger()：その月の明細を、分割払いは月々の支払額の行で返す（月間分析の利用と同じ数え方）。
#   2026-10-22 v4.6 AI分析用 ai_facts()：その月の予算・科目ごとの利用・先月比・直近3か月・よく使う店、無駄遣いの手がかり
#                   （少額の積み重ね・同じ日の同じ店・高額・定期の支払い・デリバリー/タクシー/コンビニ/カフェ）を、
#                   すべてアプリが計算して渡す（AI には計算させない）。AI分析の結果の保存 save_ai_report()。
#   2026-10-22 v4.5 カレンダーの🛒（食費を使った日）用に food_amount()：明細のうち食費の区分の合計。
#   2026-10-22 v4.4 カレンダーの「食品購入額」food_shop_avg()：その月に、決めたスーパー（設定 food_shops）で
#                   1回あたりいくら使ったか（合計 ÷ 回数）と、買い物に行った日数。
#   2026-10-22 v4.3 カレンダーの「（30日で ○円）」（per_30）と、カレンダーのメモ（月ごと・1行。cal_memos）を追加。
#   2026-10-22 v4.2 カレンダーの食費（過去60日）の合計・2人の1日・1人の1日・1人の1回（food_per_meal に追加）。
#                   ダッシュボードの締め期間の表に「先々月（締め済み）」を追加（statements の prev2）。
#   2026-10-20 v4.1 「ダイエー エスエム」「ダイエーグルメ」は食費、それ以外の「ダイエー」は日用品に（E07・E08、R02 を日用品へ）。
#                   分析の並びを「食費・消耗品費・嗜好品費・コスメ・電化製品家具費」に。電化製品家具費は消耗品費の内訳として
#                   別のブロックで出す（analysis_split）。内訳のブロックは、消耗品費の予算に対する割合と、消耗品費全体の残りを出す。
#   2026-10-20 v4.0 店名の検索：店名が検索語より少し短いだけ（7割以上の長さで、そっくり含まれる）でも見つける
#                   （スキャンで端が切れた「ヤマダストアーニシノミヤ」など）。検索のタグ（search_tags）を追加。
#   2026-10-20 v3.9 月の残り日数 days_left()（今日を含む。「あと○円/日」と同じ数え方）。
#   2026-10-17 v3.8 店名の検索：横棒の文字の違い（- ‐ － ー ― など）を同じものとして扱う。期間（何月〜何月）で絞れるようにした。
#   2026-10-17 v3.7 保険を消耗品費の共同枠から外して独立させた（既存のデータにも1回だけ）。
#                   区分の表示順 display_order()：設定タブと同じく、共同枠の区分を続けて並べる（明細タブ・ルールタブ）。
#                   1日あたりの残り per_day_left()（残り ÷ 今月の残り日数。今日を含む）。勘定科目別の利用額を共同枠でまとめる by_unit()。
#   2026-10-17 v3.6 共同枠（budget_groups）を追加。いくつかの区分で1つの予算を一緒に使う。
#                   消耗品費 22％＝Amazon・日用品・ドラッグストア・電化製品家具費・事業経費・保険、旅費交通費 2％＝交通費・車両費、
#                   嗜好品費 6％＝嗜好品・サブスク。共同枠に入った区分は自分の目標を持たない。比率の合計は100％。
#                   分析（週間・月間・年間・月額残額・過去比較）は「分析の単位」（区分1つ、または共同枠1つ）で数える。
#   2026-10-17 v3.5 区分「家具電化製品購入費」を「電化製品家具費」に改名（既存のデータにも1回だけ）。
#                   2026-10-17 の予算表の改訂版（特別枠4つを各22％、交際費8％）を反映（budget_v3。1回だけ）。
#   2026-10-17 v3.4 目標金額に「比率」と「備考」を追加。比率を入れた区分の毎月の初期値は、全体の目標×比率で計算する
#                   （recalc_ratio_targets）。2026-10-17 の予算表（全体 230,000円・食費32％ など）を既存のデータに1回だけ反映。
#   2026-10-15 v3.3 月が替わったら繰越をリセット：月の目標（全体・科目）に前の月の残り・超過を持ち越さない。
#                   週→週の繰越は同じ月の中だけ（月の最初の週は0から）。週の目標も繰越の無い月の目標から日割りする。
#   2026-10-15 v3.2 区分「家具電化製品購入費」を追加（嗜好品と日用品の間。年間分析の達成表にも）。既存のデータにも1回だけ。
#                   月間分析の「月間」用 month_plain()：繰越を入れない、設定の月の目標（その月だけの目標があればそれ）で見る。
#   2026-10-15 v3.1 年間分析の達成表の右端（月目標）用に、設定タブの月の目標額（month_target）を返す。
#   2026-10-15 v3.0 100％超の色を2段に分けた：100〜149％はレッド（forbid）、150％以上はダークレッド（forbid2）。
#                   ルールタブの店名の検索 search_txns()（店名だけが対象。全角半角・大文字小文字を区別しない）。
#   2026-10-15 v2.9 区分「コスメ」を追加（区分の並びはドラッグストアと Amazon の間、分析に出す科目と年間の達成表は
#                   Amazon とドラッグストアの間）。既存のデータにも1回だけ反映。
#                   月間分析の「タイトル」（20文字まで。month_notes）と「コメント」（month_comments）を分けた。
#                   20文字を超えていた今までのコメントは、全文をコメントへ移し、先頭20文字をタイトルに残す（1回だけ）。
#                   過去比較タブ用 past_compare()：今年・去年・一昨年の月別の利用額と目標、同じ月どうしの増減。
#   2026-10-15 v2.8 明細の店名・金額を手で直す edit_txn()。スキャンで取り込んだ明細の店名を直したときは、
#                   その読み違い（店名まるごと一致）を覚えて（scan_fixes_exact）、次回からのスキャンで自動で直す。
#   2026-10-15 v2.7 スキャンの店名の読み違いを直す fix_scan_shops()。①読み違いの置き換え表（設定 scan_fixes。
#                   初期値は dovo→povo）、②取り込み済みの店名と1文字だけ違う店名は、取り込み済みの方に合わせる。
#   2026-10-15 v2.6 取込タブの「スキャン」用 merge_scan_rows()：続けて撮った画面の行をまとめる（重なった行は1回）。
#   2026-10-11 v2.5 年間分析の達成表の科目に「交際費」を追加（日用品と光熱費の間）。
#   2026-10-11 v2.4 分析に出す科目の「光熱費」を「嗜好品」に（既存のデータにも1回だけ）。年間分析の達成表だけに出す
#                   科目の並び YEAR_TABLE_CATS を追加。平均は、確定した直近12か月（今月の前の月まで）で出す rolling_avg()。
#   2026-10-11 v2.3 年間分析：各月の予算（budget）と超過額（over_use・over_pay・科目ごとの over_amt）、科目ごとの月平均（cat_avg）を追加。
#   2026-10-11 v2.2 ダッシュボードの「先月（締め済み）」「次回支払」も、イオンは締め月に合わせる（月間分析と同じ BILL_VIEW_SHIFT）。
#   2026-10-11 v2.1 月間分析の請求額は締め月に合わせて出す bills_for_month()。イオンは10日締め・翌月2日払いなので、
#                   支払月の1か月前（例：10/2払いの請求は9月）に出す。楽天は支払月のまま。
#   2026-10-11 v2.0 ダッシュボード用 statements()：先月・今月の請求額（請求書PDF・明細書CSVの請求額）と、本日利用額・残金。
#                   明細書CSV（イオンの「ご利用明細」）を取り込んだら、その今回ご請求金額も請求額の履歴に残す（PDFが優先）。
#   2026-10-11 v1.9 請求額と予算の比べ bill_verdict() を追加（予算以下なら good、超えたら bad）。
#   2026-10-11 v1.8 請求書PDFから読んだ請求額を、請求額の履歴に「pdf」として保存（出どころを billing_src に残す）。
#   2026-10-11 v1.7 e-NAVIのCSVの取込は「請求月（支払月）ごと」に置き換える。利用日の範囲で置き換えると、
#                   売上の確定が遅れて次の月の請求に入った明細と同じ日の、前の月の請求の明細まで消していたため。
#                   請求額は明細ごとの bill（CSVの当月請求額）を足す。分割払いは取り込んだ月の bill を積み上げて残す。
#   2026-10-11 v1.6 month_pay() に、金額の出どころ（history＝請求額の履歴／csv＝CSVの支払月／calc＝締め日のルールで計算）を返すようにした。
#   2026-10-11 v1.5 e-NAVIのCSVの支払月（first_pay）が分かっている締め期間は、ダッシュボードの「先月」「次回支払」も
#                   その支払月で足した請求額（CSVの請求額と同じ値）にする。分からない期間はこれまでどおり利用日で数える。
#   2026-10-11 v1.4 カード会社の請求額の履歴（billing_history）を追加。年間分析の支払額（引き落とし）は、
#                   請求額の履歴がある月はそれを使い、無い月は明細から計算した金額を使う。
#   2026-10-11 v1.3 区分「生活費」を「光熱費」に改名（既存のデータにも1回だけ反映）。
#                   年間分析 year_summary() と、月ごとのコメント（settings の month_notes）を追加。
#   2026-10-11 v1.2 分析に出す科目の初期値を「食費・Amazon・ドラッグストア・日用品・生活費」に（既存のデータにも1回だけ反映）。
#                   その科目を使った日数 use_days() を追加（月間分析の「利用回数」）。
#   2026-10-11 v1.1 取込の計画に「ファイル（コピー）に無いので外れる明細」（dropped）を追加。
#                   コピーが一部だけだったときに、消える明細を確定前に確かめられるようにするため。
# =============================================
"""Card Management のロジック層（唯一の判定・計算の置き場所）。

画面（Card Management.py の HTML/JS）・読込（csv_loader.py）・保存（storage.py）は
ロジックを持たず、ここが返した値を表示・保存するだけにする（FX でいうインジの役割）。
日付はすべて 'YYYY-MM-DD' の文字列、月は 'YYYY-MM' の文字列で扱う。
"""
import copy
import math
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, timedelta, datetime

import csv_loader

CARDS = {"rakuten": "楽天JCB", "rakuten_visa": "楽天VISA", "aeon": "イオン"}   # 表示の順もこの順


CASH = "cash"
CARD_NAMES = dict(CARDS, cash="現金")                # 表示用（カード3枚＋現金）


def card_kind(card):
    """カードの仲間：楽天JCB・楽天VISA は 'rakuten'（e-NAVI・末日締め・27日払い）、イオンは 'aeon'。"""
    return "aeon" if card == "aeon" else "rakuten"
UNCAT = "未分類"
CATEGORIES = ["食費", "ドラッグストア", "コスメ", "Amazon", "嗜好品", "電化製品家具費", "日用品", "光熱費", "事業経費", "交通費",
              "車両費", "医療費", "通信費", "保険", "サブスク", "衣料", "交際費"]
# 2026-10-11 に指定された並び（既存のデータにも1回だけ反映する。ここに無い区分は後ろに元の順で並べる）
CATEGORY_ORDER_V2 = ["食費", "ドラッグストア", "コスメ", "Amazon", "嗜好品", "電化製品家具費", "日用品", "光熱費", "事業経費", "交通費",
                     "車両費", "医療費", "通信費", "保険", "サブスク"]
# あとから足した区分（既存のデータには1回だけ追加する。区分名を変えたあとに勝手に戻らないよう印を付ける）
ADDED_CATEGORIES = [("ドラッグストア", "日用品"), ("保険", "医療費"), ("Amazon", "ドラッグストア"), ("コスメ", "ドラッグストア"), ("電化製品家具費", "嗜好品")]     # (追加する区分, この区分のすぐ後ろに置く)

# 週間分析・月間分析・週間残額に出す科目（2026-10-11 指定。既存のデータにも1回だけ反映）
ANALYSIS_V2 = ["食費", "Amazon", "コスメ", "ドラッグストア", "日用品", "嗜好品"]
# 2026-10-20 の分析の並び：食費・消耗品費（Amazon など）・嗜好品費（嗜好品）・コスメ・電化製品家具費（消耗品費の内訳）
ANALYSIS_V5 = ["食費", "Amazon", "ドラッグストア", "日用品", "嗜好品", "コスメ", "電化製品家具費"]
# 2026-10-25 の分析の並び（分析の単位の名前。共同枠は共同枠の名前）
ANALYSIS_ORDER_V6 = ["食費", "消耗品費", "嗜好品費", "コスメ", "電化製品家具費", "衣料", "通信費", "保険",
                     "交際費", "医療費", "光熱費", "旅費交通費"]
ANALYSIS_SPLIT = []                               # 共同枠に入っていても、内訳として別のブロックで出す区分（今は無し）
# 年間分析の「予算の達成表」だけに出す科目（全体の行の下に、この順で並べる）
YEAR_TABLE_CATS = ["食費", "Amazon", "コスメ", "ドラッグストア", "嗜好品", "電化製品家具費", "日用品", "交際費", "光熱費", "交通費", "車両費", "衣料", "通信費", "保険"]

# カレンダーの金額の色分け（1日の利用額）
DAY_LEVELS = [(20000, "high"), (10000, "mid")]                   # 2万円超＝赤、1万円超＝ホワイトイエロー

# 勘定ルール（上から順に照合し、最初に一致したもので決める。照合は正規化後の店名に対する部分一致）
RULES = [
    # 追加ルール（初期ルールより優先）
    {"id": "R27", "match": "クリーマ", "cat": "衣料"},
    {"id": "R28", "match": "阪神・にしのみや", "cat": "食費"},
    {"id": "R29", "match": "イー デパート", "cat": "交際費"},
    {"id": "R30", "match": "スクエア ウミノキ", "cat": "嗜好品"},
    {"id": "R31", "match": "モンテメール", "cat": "光熱費"},
    {"id": "R32", "match": "エビスタ", "cat": "食費"},
    {"id": "R33", "match": "ららぽーと甲子園", "cat": "光熱費"},
    {"id": "R34", "match": "ヤマダストア", "cat": "食費"},
    {"id": "R35", "match": "ANTHROPIC", "cat": "サブスク"},
    {"id": "R36", "match": "スクエア マジア", "cat": "嗜好品"},
    {"id": "R37", "match": "CLUB GNU", "cat": "嗜好品"},
    # e-NAVIの明細CSVで増えた本人分（2026-10-11）
    {"id": "E01", "match": "オリツクスセイメイ", "cat": "保険"},
    {"id": "E02", "match": "少額短期保険", "cat": "保険"},
    {"id": "E03", "match": "チューリッヒ", "cat": "保険"},
    {"id": "E04", "match": "オプテージ", "cat": "通信費"},
    {"id": "E05", "match": "エネクスライフサービス", "cat": "光熱費"},
    {"id": "E06", "match": "大阪ガス", "cat": "光熱費"},
    # 2026-10-20：ダイエーの食品売場は食費（R02「ダイエー」＝日用品 より先に照合する）
    {"id": "E07", "match": "ダイエー エスエム", "cat": "食費"},
    {"id": "E08", "match": "ダイエーグルメ", "cat": "食費"},
    # 初期ルール
    {"id": "R01", "match": "ヒヨウゴイカダイガクビヨ", "cat": "医療費"},
    {"id": "R02", "match": "ダイエー", "cat": "日用品"},              # 2026-10-20：ダイエー（エスエム・グルメ以外）は日用品
    {"id": "R03", "match": "ライフ", "cat": "食費"},
    {"id": "R04", "match": "ビツグビーンズ", "cat": "食費"},
    {"id": "R05", "match": "ギヨウムスーパー", "cat": "食費"},
    {"id": "R06", "match": "セブンーイレブン", "cat": "食費"},
    {"id": "R07", "match": "ファミリーマート", "cat": "食費"},
    {"id": "R08", "match": "ローソン", "cat": "食費"},
    {"id": "R09", "match": "ブーランジエリー", "cat": "食費"},
    {"id": "R10", "match": "タリーズ", "cat": "食費"},
    {"id": "R11", "match": "ウーバーイーツ", "cat": "食費"},
    {"id": "R12", "match": "オトワズシ", "cat": "食費"},
    {"id": "R13", "match": "ウエルシア", "cat": "日用品"},
    {"id": "R14", "match": "ダイソー", "cat": "日用品"},
    {"id": "R15", "match": "ニトリ", "cat": "日用品"},
    {"id": "R16", "match": "無印良品", "cat": "日用品"},
    {"id": "R17", "match": "ジーユー", "cat": "日用品"},
    {"id": "R18", "match": "アマゾン", "cat": "Amazon"},
    {"id": "R19", "match": "ゴーアプリ", "cat": "交通費"},
    {"id": "R20", "match": "タイムズカー", "cat": "車両費"},
    {"id": "R21", "match": "ドコモ", "cat": "通信費"},
    {"id": "R22", "match": "povo", "cat": "通信費"},
    {"id": "R23", "match": "ネツトフリツクス", "cat": "サブスク"},
    {"id": "R24", "match": "NETFLIX", "cat": "サブスク"},
    {"id": "R25", "match": "アツプルドツトコム", "cat": "サブスク"},
    {"id": "R26", "match": "ロリポツプ", "cat": "事業経費"},
]
MANUAL_RULE = {"id": "手動", "match": "", "manual": True}

# 達成率の色帯（グレーは100%超の禁止エリア専用）
BANDS = [
    {"from": 0, "to": 15, "color": "#7B5CD6"}, {"from": 15, "to": 30, "color": "#4F5BD5"},
    {"from": 30, "to": 50, "color": "#2F8FE0"}, {"from": 50, "to": 70, "color": "#2BB673"},
    {"from": 70, "to": 85, "color": "#F2C230"}, {"from": 85, "to": 93, "color": "#F28C28"},
    {"from": 93, "to": 100, "color": "#8B5A2B"},   # 93〜100％はブラウン（赤は101％以上の禁止エリアだけ）
]
FORBID_COLOR = "forbid"     # 100〜149％：画面側でレッドの禁止エリアとして描く印
FORBID2_COLOR = "forbid2"   # 150％以上：画面側でダークレッドの禁止エリアとして描く印
OVER2_PCT = 150
PCT_ZERO_TARGET = 999       # 目標0円で利用がある場合の印


def default_settings():
    return {
        "default_target": 300000, "targets": {},
        "carry_month": True, "carry_week": True, "carry_start": "2026-09",
        "week_start": 1,                         # 1=月曜始まり、0=日曜始まり
        "important": 30000, "top": 100000,
        "cat_default": {"食費": 170000, "日用品": 40000, "嗜好品": 10000, "光熱費": 10000},
        "cat_targets": {},
        "categories": list(CATEGORIES),
        "analysis_cats": list(ANALYSIS_V2),
        "cat_alias": {},                         # 区分名の変更（元の名前 → いまの名前）
        "theme": "light",
        "month_notes": {},                       # 月ごとのコメント（'YYYY-MM' → 文）
        "scan_fixes": {"dovo": "povo"},
        "search_tags": ["ヤマダストア-ニシノミヤテン"],
        "flags": [],
        "no_analysis": [],                       # ルールタブで「分析に加えない」にしたカードの明細のid
        "cash_hidden": [],                       # 現金タブの「分析に加えない」現金                             # 明細タブの「注目」を付けた明細のid
        "new_batches": [],                       # NEW：直近2回の取り込み（確定）の日時
        "food_shops": list(FOOD_SHOPS),          # カレンダーの「食品購入額」で数えるスーパー   # 明細タブの「店名で検索」のタグ（押すとすぐ検索）          # スキャン（画像の読み取り）でよくある読み違い → 正しい表記
        "budget_groups": [],                     # 共同枠（いくつかの区分で1つの予算を一緒に使う）
        "billing_history": {},                   # カード会社の請求額の履歴（カード → {'YYYY-MM'(支払月): 金額}）
    }


@dataclass
class CardData:
    """保存されるデータ一式（storage.py が DB と相互変換する）。"""
    txns: list = field(default_factory=list)          # 明細
    dups: list = field(default_factory=list)          # ファイル内の重複で外した明細
    log: list = field(default_factory=list)           # 取込の履歴（新しい順）
    allow: dict = field(default_factory=dict)         # 復元で許可した重複キー → 許可件数
    memos: dict = field(default_factory=dict)         # 明細ID → メモ
    manual: dict = field(default_factory=dict)        # 明細ID → 手動で決めた区分
    custom_rules: list = field(default_factory=list)  # ルールタブで追加したルール（新しい順）
    settings: dict = field(default_factory=default_settings)
    seq: int = 1                                      # 明細IDの通し番号

    def ensure(self):
        """古いデータにも設定項目をそろえる。"""
        base = default_settings()
        for k, v in base.items():
            self.settings.setdefault(k, copy.deepcopy(v))
        if self.settings.get("theme") not in ("light", "dark"):
            self.settings["theme"] = "light"
        done = self.settings.setdefault("added_categories", [])     # 古いデータには無い → ここで1回だけ追加
        if "rename_医療" not in done:                               # 「医療」→「医療費」（1回だけ）
            cats = self.settings["categories"]
            if "医療" in cats and "医療費" not in cats:
                _rename_raw(self, "医療", "医療費")
            done.append("rename_医療")
        if "rename_生活費" not in done:                             # 「生活費」→「光熱費」（1回だけ）
            cats = self.settings["categories"]
            if "光熱費" in cats and "生活費" in cats:
                cats.remove("光熱費")                                # 古いデータに両方ある場合は生活費の位置を使う
            if "生活費" in cats:
                _rename_raw(self, "生活費", "光熱費")
            done.append("rename_生活費")
        if "rename_家具" not in done:                               # 「家具電化製品購入費」→「電化製品家具費」（1回だけ）
            cats = self.settings["categories"]
            if "家具電化製品購入費" in cats and "電化製品家具費" not in cats:
                _rename_raw(self, "家具電化製品購入費", "電化製品家具費")
            done.append("rename_家具")
        for name, after in ADDED_CATEGORIES:
            if name in done:
                continue
            cats = self.settings["categories"]
            if name not in cats:
                i = cats.index(after) + 1 if after in cats else len(cats)
                cats.insert(i, name)
            done.append(name)
        if "order_v2" not in done:                                  # 指定の並び（1回だけ。あとで▲▼で変えても戻さない）
            cats = self.settings["categories"]
            head = [c for c in CATEGORY_ORDER_V2 if c in cats]
            self.settings["categories"] = head + [c for c in cats if c not in head]
            done.append("order_v2")
        if "analysis_v2" not in done:                               # 分析に出す科目（1回だけ。あとで設定で変えても戻さない）
            self.settings["analysis_cats"] = [c for c in ANALYSIS_V2 if c in self.settings["categories"]]
            done.append("analysis_v2")
        if "analysis_v6" not in done:                               # 分析の並びを ANALYSIS_ORDER_V6 の順に（1回だけ）
            self._done_v6 = True
        if "analysis_v5" not in done:                               # 分析の並び：食費・消耗品費・嗜好品費・コスメ・電化製品家具費（1回だけ）
            cats = self.settings["categories"]
            self.settings["analysis_cats"] = [c for c in ANALYSIS_V5 if c in cats]
            self.settings["analysis_split"] = [c for c in ANALYSIS_SPLIT if c in cats]
            done.append("analysis_v5")
        if "analysis_v4" not in done:                               # 分析に出す科目に「コスメ」（Amazon の後ろ。1回だけ）
            ac = self.settings.setdefault("analysis_cats", list(ANALYSIS_V2))
            if "コスメ" not in ac and "コスメ" in self.settings["categories"]:
                ac.insert(ac.index("Amazon") + 1 if "Amazon" in ac else len(ac), "コスメ")
            done.append("analysis_v4")
        if "budget_v3" not in done:                                 # 2026-10-17 の予算表・改訂版（1回だけ）
            apply_budget_v2(self)
            done.extend(x for x in ("budget_v2", "budget_v3") if x not in done)
        if "fp_fix_v1" not in done:                                 # 決まりより前の支払月に入っていた1回払いを直す（1回だけ）
            for x in self.txns:
                if pay_count(x) <= 1 and x.get("first_pay") and x["first_pay"] < rule_pay_ym(x):
                    x["first_pay"] = rule_pay_ym(x)
            done.append("fp_fix_v1")
        if "aeon_fp_v1" not in done:                                # イオンのページのコピー・スキャンの支払月の記録を外す（1回だけ）
            for x in self.txns:
                if x["card"] == "aeon" and x.get("first_pay") and str(x.get("file", "")).startswith(("クリップボード", "スキャン", "copy")) \
                        and pay_count(x) <= 1:
                    x.pop("first_pay", None)
            done.append("aeon_fp_v1")
        if "groups_v1" not in done:                                 # 共同枠（1回だけ）
            apply_groups_v1(self)
            done.append("groups_v1")
        if "groups_v3" not in done:                                 # 電化製品家具費を消耗品費から外して独立（1回だけ）
            for g in self.settings.get("budget_groups", []):
                if g["name"] == "消耗品費" and "電化製品家具費" in g["members"]:
                    g["members"] = [m for m in g["members"] if m != "電化製品家具費"]
                    g["note"] = g.get("note", "").replace("・電化製品家具費", "")
            self.settings["analysis_split"] = [c for c in self.settings.get("analysis_split", []) if c != "電化製品家具費"]
            done.append("groups_v3")
        if "groups_v2" not in done:                                 # 保険を消耗品費から外して独立（1回だけ）
            for g in self.settings.get("budget_groups", []):
                if g["name"] == "消耗品費" and "保険" in g["members"]:
                    g["members"] = [m for m in g["members"] if m != "保険"]
                    g["note"] = g.get("note", "").replace("・保険", "")
            done.append("groups_v2")
        if "notes_v2" not in done:                                  # タイトル（20文字）とコメントに分ける（1回だけ）
            notes = self.settings.setdefault("month_notes", {})
            comments = self.settings.setdefault("month_comments", {})
            for ym, s in list(notes.items()):
                if len(s) > TITLE_MAX:
                    comments.setdefault(ym, s)
                    notes[ym] = s[:TITLE_MAX]
            done.append("notes_v2")
        if "analysis_v3" not in done:                               # 「光熱費」→「嗜好品」（1回だけ）
            ac = self.settings["analysis_cats"]
            if "光熱費" in ac:
                ac[ac.index("光熱費")] = "嗜好品"
            self.settings["analysis_cats"] = list(dict.fromkeys(c for c in ac if c in self.settings["categories"]))
            done.append("analysis_v3")
        if "food_split_v1" not in done:                             # 食費 → 食品購入費＋外食（合算枠「食費」。1回だけ）
            split_food(self)
            done.append("food_split_v1")
        if getattr(self, "_done_v6", False):                      # 並べ替えは共同枠ができてから行う
            self._done_v6 = False
            order = {k: n for n, k in enumerate(ANALYSIS_ORDER_V6)}
            def unit_key(c):
                g = next((g for g in self.settings.get("budget_groups", []) if c in g["members"]), None)
                return g["name"] if g else c
            ac = self.settings.get("analysis_cats", [])
            self.settings["analysis_cats"] = sorted(ac, key=lambda c: (order.get(unit_key(c), len(order)), ac.index(c)))
            self.settings.setdefault("added_categories", []).append("analysis_v6")
        return self


def _rename_raw(data, old, new):
    """区分名の置き換え（ルールの中の名前は card_logic 側で変えたので、保存データ側だけを直す）。"""
    s = data.settings
    s["categories"] = [new if c == old else c for c in s["categories"]]
    s["analysis_cats"] = [new if c == old else c for c in s.get("analysis_cats", [])]
    for r in data.custom_rules:
        if r.get("cat") == old:
            r["cat"] = new
    for i in list(data.manual):
        if data.manual[i] == old:
            data.manual[i] = new
    if old in s.get("cat_default", {}):
        s["cat_default"][new] = s["cat_default"].pop(old)
    for m in s.get("cat_targets", {}).values():
        if old in m:
            m[new] = m.pop(old)
    for k in list(s.get("cat_alias", {})):
        if s["cat_alias"][k] == old:
            s["cat_alias"][k] = new


# ── 小道具 ───────────────────────────────────────────
def js_round(x):
    """JS の Math.round と同じ丸め（0.5 は正の方向へ）。プレビューと数字を一致させるため。"""
    return math.floor(x + 0.5)


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def to_date(s):
    return date(int(s[0:4]), int(s[5:7]), int(s[8:10]))


def ym_of(d):
    return d[:7]


def dim(ym):
    y, m = int(ym[:4]), int(ym[5:7])
    nxt = date(y + (m == 12), 1 if m == 12 else m + 1, 1)
    return (nxt - date(y, m, 1)).days


def prev_ym(ym):
    y, m = int(ym[:4]), int(ym[5:7])
    return "%d-12" % (y - 1) if m == 1 else "%d-%02d" % (y, m - 1)


def next_ym(ym):
    y, m = int(ym[:4]), int(ym[5:7])
    return "%d-01" % (y + 1) if m == 12 else "%d-%02d" % (y, m + 1)


def month_range(ym):
    return "%s-01" % ym, "%s-%02d" % (ym, dim(ym))


def js_dow(d):
    """曜日（JS と同じく 日=0〜土=6）。"""
    return (to_date(d).weekday() + 1) % 7


# ── 店名の正規化・形式の判定・重複キー ─────────────────────
def norm_shop(s):
    # 半角ハイフンの長音（ダイエ-）だけを「ー」に直す。全角の区切り（ヤマダストア－）はそのまま
    t = re.sub(r"([\u30A0-\u30FF\uFF66-\uFF9F])-", r"\1ー", s)
    t = unicodedata.normalize("NFKC", t)
    t = re.sub(r"^JCB国内利用\s*JCB\s*", "", t)
    t = re.sub(r"(\s+\d{4,})+$", "", t)          # 末尾の店舗番号（複数並ぶ場合も）
    return re.sub(r"\s+", " ", t).strip()


def detect_format(text):
    """ファイルの形式を見分ける（取込枠の取り違え検知）。'rakuten' / 'aeon' / None"""
    L = [x.strip() for x in csv_loader.lines(text) if x.strip()]
    if not L:
        return None
    if re.fullmatch(r"\d{4}/\d{1,2}/\d{1,2}", L[0]) or csv_loader.is_enavi_csv(text):
        return "rakuten"
    if csv_loader.is_aeon_csv(text):
        return "aeon"
    if len(L) > 1 and re.fullmatch(r"\d{4}年\d{1,2}月\d{1,2}日", L[1]):
        return "aeon"
    return None


def txn_key(r):
    """重複判定キー：カード種別＋利用日＋店名＋金額（イオンは利用者も）。"""
    return "|".join([r["card"], r["date"], r["shop"], str(r["amount"]),
                     r.get("user", "") if r["card"] == "aeon" else ""])


# ── 仕分け ──────────────────────────────────────────
def alias(data, cat):
    return data.settings["cat_alias"].get(cat, cat)


def all_rules(data):
    return list(data.custom_rules) + RULES


def rule_kind(r):
    if r.get("ui"):
        return "画面で追加"
    return "初期" if r["id"].startswith("R") and int(r["id"][1:]) < 27 else "追加"


def classify(data, t):
    """戻り値: {'cat': 区分, 'rule': 当てはまったルール（手動なら MANUAL_RULE、なしなら None）}"""
    if t.get("id") and t["id"] in data.manual:
        return {"cat": data.manual[t["id"]], "rule": MANUAL_RULE}
    s = t["shop"].lower()
    for r in all_rules(data):
        if unicodedata.normalize("NFKC", r["match"]).lower() in s:
            return {"cat": alias(data, r["cat"]), "rule": r}
    return {"cat": UNCAT, "rule": None}


def add_rule(data, shop, cat):
    """ルールタブで区分を変えたとき（同じ店すべて）：その店名の部分一致ルールを先頭に追加する。"""
    r = next((x for x in data.custom_rules if x["match"] == shop), None)
    if r:
        r["cat"], r["updated"] = cat, now_str()
        data.custom_rules = [r] + [x for x in data.custom_rules if x is not r]
    else:
        nxt = 1 + max([0] + [int(x["id"][1:]) for x in all_rules(data) if x["id"].startswith("R")])   # E01〜はe-NAVI用の別番号
        r = {"id": "R%02d" % nxt, "match": shop, "cat": cat, "ui": True, "added": now_str()}
        data.custom_rules.insert(0, r)
    hits = sum(1 for t in data.txns if classify(data, t)["rule"] is r)
    return {"rule": r, "hits": hits}


def set_manual(data, txn_id, cat):
    data.manual[txn_id] = cat


def clear_manual(data, txn_id):
    data.manual.pop(txn_id, None)


def rule_stats(data):
    rules = all_rules(data)
    st = {id(r): {"n": 0, "sum": 0} for r in rules}
    for t in data.txns:
        r = classify(data, t)["rule"]
        if r is not None and id(r) in st:
            st[id(r)]["n"] += 1
            st[id(r)]["sum"] += t["amount"]
    return [{"rule": r, "kind": rule_kind(r), "cat": alias(data, r["cat"]), **st[id(r)]} for r in rules]


def by_category(data, txns):
    m = {}
    for t in txns:
        c = classify(data, t)["cat"]
        g = m.setdefault(c, {"cat": c, "n": 0, "sum": 0})
        g["n"] += 1
        g["sum"] += t["amount"]
    return sorted(m.values(), key=lambda g: (g["cat"] == UNCAT, -g["sum"]))


def display_order(data):
    """区分の表示順：設定タブと同じく、共同枠に入った区分は、その共同枠の最初の区分の位置に続けて並べる。"""
    out, seen = [], set()
    for c in data.settings["categories"]:
        g = group_of(data, c)
        if g:
            if g["name"] in seen:
                continue
            seen.add(g["name"])
            out += group_members(data, g)
        else:
            out.append(c)
    return out


def group_by_category(data, txns):
    """明細タブ・ルールタブ用：区分の並び（設定タブと同じ順）にまとめる。未分類はいちばん下。"""
    order = {c: i for i, c in enumerate(display_order(data))}
    out = []
    groups = sorted(by_category(data, txns), key=lambda g: (g["cat"] == UNCAT, order.get(g["cat"], len(order)), -g["sum"]))
    for g in groups:
        items = [t for t in txns if classify(data, t)["cat"] == g["cat"]]
        items.sort(key=lambda t: (t["date"], t["amount"]), reverse=True)
        grp = group_of(data, g["cat"])
        out.append({**g, "items": items, "group": grp["name"] if grp else None})
    return out


# ── 取込（置き換え方式） ───────────────────────────────
def plan_import(data, card, file_name, text, reader=None):
    """取り込みの計画。ページの「金額調整あり」の明細の符号（返金のマイナスか、そのままのプラスか）も、ここで決める。
       まずマイナス（返金）で計画し、ページのお支払い金額に合わずプラスなら合うときだけプラスにする。"""
    p = _plan_import_core(data, card, file_name, text, reader, adjust_sign=-1)
    if not p.get("ok") or not p.get("has_adjust"):
        return p
    st = p.get("statement") or {}
    pay_ym, pay_total = st.get("pay_ym"), st.get("pay_total")

    def total_of(plan):
        d2 = copy.deepcopy(data)
        commit_import(d2, copy.deepcopy(plan))
        return statement_rows(d2, card, pay_ym)["total"]
    def already_plus():                                # すでに同じ明細がプラスで入っているか
        return any(x["card"] == card and x["date"] == a["date"] and x["amount"] == abs(a["amount"])
                   and _same_shop(x.get("shop_raw") or x["shop"], a["shop_raw"]) for a in p.get("adjusted", []) for x in data.txns)
    if pay_ym and pay_total is not None:
        t_neg = total_of(p)
        if t_neg == pay_total:
            use_pos = False                            # マイナス（返金）で、お支払い金額に合う
        else:
            p2 = _plan_import_core(data, card, file_name, text, reader, adjust_sign=1)
            t_pos = total_of(p2) if p2.get("ok") else None
            use_pos = t_pos == pay_total or (t_pos != pay_total and already_plus())   # どちらも合わなければ、入っている明細に合わせる
    else:                                              # お支払い金額が分からない：すでに同じ明細がプラスで入っていれば合わせる
        use_pos = already_plus()
    if use_pos:
        p = _plan_import_core(data, card, file_name, text, reader, adjust_sign=1)
    p["adjust_sign"] = 1 if use_pos else -1
    return p


def _plan_import_core(data, card, file_name, text, reader=None, adjust_sign=-1):
    """ファイルの期間内にある同じカードの明細を外し、ファイルの内容で入れ替える計画を作る（保存はしない）。
       reader を渡すと形式の判定を飛ばしてそれで読む（クリップボードのページのコピーなど）。"""
    if reader is None:
        fmt = detect_format(text)
        if fmt is None:
            return {"ok": False, "message": "このファイルは楽天・イオンどちらの明細形式とも一致しません。ダウンロードしたファイルか確認してください。"}
        if fmt != card_kind(card):
            name = "楽天（JCB・VISA）" if fmt == "rakuten" else CARDS[fmt]
            return {"ok": False, "message": "このファイルは%sカードの形式です。%sの枠に入れてください。" % (name, name)}
        recs0, errors, notes = csv_loader.read_card(card, text)
    else:
        recs0, errors, notes = reader(text)
    has_adjust = any(r.get("adjust") for r in recs0)               # 金額調整あり：符号は plan_import が決める
    recs0 = [dict(r, amount=adjust_sign * abs(r["amount"])) if r.get("adjust") else r for r in recs0]
    notes = dict(notes, adjusted=[dict(a, amount=adjust_sign * abs(a["amount"])) for a in notes.get("adjusted", [])])
    if not recs0:
        return {"ok": False, "message": "読み取れる明細がありませんでした。"}
    recs = [dict({k: v for k, v in r.items() if k not in ("in_range", "weak", "adjust")}, card=card, shop=norm_shop(r["shop_raw"]),
                 file=file_name, seq=i, _range=r.get("in_range", True), _weak=r.get("weak", False)) for i, r in enumerate(recs0)]
    if card_kind(card) == "rakuten" and notes.get("keep_refunds") and not (notes.get("statement") or {}).get("pay_ym"):
        # ページのコピー・スキャンで支払月の見出しが無いとき：1回払いの多くが入る支払月を、そのページの支払月とみなす
        from collections import Counter
        cnt = Counter(first_pay_ym(dict(r, first_pay=None)) for r in recs if pay_count(r) <= 1 and r.get("_range", True))
        if cnt:
            notes = dict(notes, statement=dict(notes.get("statement") or {}, pay_ym=cnt.most_common(1)[0][0], inferred=True))
            for r in recs:                                          # 分割払い：「○回目」から1回目の支払月を出す
                if pay_count(r) > 1 and not r.get("first_pay") and r.get("k"):
                    r["first_pay"] = _first_from_k(notes["statement"]["pay_ym"], r["k"])
    if notes.get("keep_refunds"):                                    # ページのコピー・スキャン：店名が切れていても、アプリの同じ明細にそろえる
        pool = {}
        for x in data.txns:
            if x["card"] == card and pay_count(x) <= 1:
                pool.setdefault((x["date"], x["amount"]), []).append(x)
        used = set()
        for r in recs:
            if pay_count(r) > 1:
                continue
            for x in pool.get((r["date"], r["amount"]), []):
                if x["id"] in used or (card == "aeon" and x.get("user", "") != r.get("user", "")):
                    continue
                if x["shop"] != r["shop"] and _same_shop(x.get("shop_raw") or x["shop"], r["shop_raw"]):
                    longer = x if len(x["shop"]) >= len(r["shop"]) else None
                    if longer:                                      # アプリの長い店名（CSVなど）を残す
                        r["shop_raw"], r["shop"] = x.get("shop_raw") or x["shop"], x["shop"]
                    used.add(x["id"])
                    break
                if x["shop"] == r["shop"]:
                    used.add(x["id"])
                    break
    sig = lambda x: (x["date"], x["shop"], pay_count(x))          # 分割払いは「利用日・店名・回数」で同じ購入とみなす
    have_sig = {sig(x) for x in data.txns if x["card"] == card and pay_count(x) > 1}
    inst_fix = []                                                    # ページの「○回目」に合わせて、1回目の支払月を直す分割払い
    by_sig = {sig(x): x for x in data.txns if x["card"] == card and pay_count(x) > 1}
    for r in recs:
        if r["_weak"] and sig(r) in have_sig and r.get("first_pay"):
            x = by_sig[sig(r)]
            if x.get("first_pay") != r["first_pay"]:
                inst_fix.append({"id": x["id"], "first_pay": r["first_pay"], "old": x.get("first_pay") or first_pay_ym(x),
                                 "shop": x.get("shop_raw") or x["shop"], "date": x["date"], "n": pay_count(x)})
    recs = [r for r in recs if not (r["_weak"] and sig(r) in have_sig)]   # ページのコピーの分割払いは既存を上書きしない
    # 請求月の決まっていない行（「11月以降」など）は、同じ明細がほかのCSVで請求月まで決まっていれば取り込まない
    # （新しい月のCSVを先に読み、あとから古い月のCSVを読んだときに、二重にならないようにする）
    stmt_yms0 = {r["first_pay"] for r in recs if r.get("first_pay") and pay_count(r) <= 1}
    pym0 = (notes.get("statement") or {}).get("pay_ym")             # ページのコピーなら、そのページの請求月
    if pym0:
        stmt_yms0 = stmt_yms0 | {pym0}
    page_keys = {txn_key(r) for r in recs if pay_count(r) <= 1} if pym0 else set()   # ページにある1回払い
    fixed = {}
    for x in data.txns:
        if x["card"] == card and pay_count(x) <= 1 and x.get("first_pay") and x["first_pay"] not in stmt_yms0 \
                and txn_key(x) not in page_keys:                      # ページにある明細は、ページの支払月へ移す
            fixed[txn_key(x)] = fixed.get(txn_key(x), 0) + 1
    kept_recs = []
    for r in recs:
        k = txn_key(r)
        if pay_count(r) <= 1 and not r.get("first_pay") and fixed.get(k, 0) > 0:
            fixed[k] -= 1
            continue
        kept_recs.append(r)
    recs = kept_recs
    if not recs:
        return {"ok": False, "message": "新しく取り込む明細がありませんでした（すべて、ほかの月の請求として取り込み済みです）。"}
    # 置き換える期間は、通常の明細（1回払いなど）の利用日だけで決める。
    # 分割払いの行は購入日が昔なので期間に含めず、同じ購入（同じ内容）だけを入れ替える。
    ranged = [r for r in recs if r["_range"]] or recs
    d_from = min(r["date"] for r in ranged)
    d_to = max(r["date"] for r in ranged)
    out_sigs = {sig(r) for r in recs if not r["_range"]}
    keep_refunds = notes.get("keep_refunds")                       # ページのコピー：返金の明細は残す
    stmt_yms = {r["first_pay"] for r in recs if r.get("first_pay") and pay_count(r) <= 1}   # このファイルの請求月
    page_ym = (notes.get("statement") or {}).get("pay_ym")

    def replaceable(x):
        """利用日の範囲内の1回払いのうち、入れ替えてよいもの。ほかの請求月に入っている明細は残す。"""
        fp = x.get("first_pay")
        if stmt_yms:                                   # 請求月の分かるCSV：同じ請求月か、請求月の決まっていない明細だけ
            return fp in stmt_yms or not fp
        if keep_refunds and x.get("pay") == "キャンセル":
            return False
        if fp and (page_ym is None or fp != page_ym):  # ページのコピー：CSVで請求月の決まった明細は守る
            return txn_key(x) in page_keys             # （ただし、そのページに載っている明細はページの支払月へ移す）
        return True

    remove = [x for x in data.txns if x["card"] == card and
              ((pay_count(x) <= 1 and ((d_from <= x["date"] <= d_to and replaceable(x)) or (stmt_yms and x.get("first_pay") in stmt_yms)))
               or (pay_count(x) > 1 and sig(x) in out_sigs))]
    for r in recs:
        r.pop("_range", None)
        r.pop("_weak", None)
    # ファイル内の重複（同じ内容が2行）は1件だけ残す。復元で許可した分は残す
    have, add, dup = {}, [], []
    for r in recs:
        k = txn_key(r)
        if have.get(k, 0) >= 1 + data.allow.get(k, 0):
            dup.append(r)
        else:
            add.append(r)
            have[k] = have.get(k, 0) + 1
    # メモ・手動修正の引き継ぎ先を、同じ内容の明細で探す
    pool = {}
    for x in remove:
        pool.setdefault(txn_key(x), []).append(x)
    for r in add:
        q = pool.get(txn_key(r))
        if q:
            r["from"] = q.pop(0)["id"]
    inst_pool = {sig(x): x for x in remove if pay_count(x) > 1}        # 分割払いは金額（支払総額）が違っても同じ購入
    for r in add:
        if not r.get("from") and pay_count(r) > 1 and sig(r) in inst_pool:
            r["from"] = inst_pool[sig(r)]["id"]
    kept = {r["from"] for r in add if r.get("from")}
    if keep_refunds:                                                 # ページの返金が、CSVのキャンセルの明細と同じなら足さない
        rm = {x["id"] for x in remove}
        cancels = [x for x in data.txns if x["card"] == card and x.get("pay") == "キャンセル" and x["id"] not in rm]
        for r in [r for r in add if r["amount"] < 0 and not r.get("from")]:
            c = next((x for x in cancels if x["amount"] == r["amount"] and _same_shop(x.get("shop_raw") or x["shop"], r["shop_raw"])), None)
            if c:
                cancels.remove(c)
                add.remove(r)
    if pym0:                                                         # ページの1回払いは、そのページの支払月に入る
        for r in add:
            if pay_count(r) <= 1 and not r.get("first_pay"):
                r["first_pay"] = pym0
    for r in add:                                                    # ただし、決まりより前の支払月にはしない（締めのあとのご利用）
        if pay_count(r) <= 1 and r.get("first_pay") and r["first_pay"] < rule_pay_ym(r):
            r["first_pay"] = rule_pay_ym(r)
    dropped = [x for x in remove if x["id"] not in kept]           # ファイルに同じ明細が無く、確定すると消えるもの
    lost = [x for x in remove if x["id"] not in kept and (x["id"] in data.memos or x["id"] in data.manual)]
    carried = sum(1 for r in add if r.get("from") and (r["from"] in data.memos or r["from"] in data.manual))
    return {"ok": True, "card": card, "file": file_name, "from": d_from, "to": d_to,
            "add": add, "dup": dup, "remove": remove, "lost": lost, "carried": carried, "errors": errors, "dropped": dropped,
            "cancel": [dict(c, shop=norm_shop(c["shop_raw"])) for c in notes["cancel"]], "installments": notes["installments"],
            "statement": notes.get("statement"), "adjusted": [dict(a, shop=norm_shop(a["shop_raw"])) for a in notes.get("adjusted", [])],
            "inst_fix": inst_fix, "has_adjust": has_adjust}


def commit_import(data, plan, at=None):
    """plan_import の計画を data に反映する（storage.py が保存する）。"""
    at = at or now_str()
    fixes = {f["id"]: f["first_pay"] for f in plan.get("inst_fix", [])}
    for x in data.txns:                                              # 分割払いの1回目の支払月を、ページに合わせて直す
        if x["id"] in fixes:
            x["first_pay"] = fixes[x["id"]]
    ids = {x["id"] for x in plan["remove"]}
    old = {x["id"]: x for x in plan["remove"]}
    data.txns = [x for x in data.txns if x["id"] not in ids]
    for r in plan["add"]:
        rec = {k: v for k, v in r.items() if k != "from"}
        nid = "t%d" % data.seq
        data.seq += 1
        src = r.get("from")
        if src and old.get(src, {}).get("first_pay") and not rec.get("first_pay"):
            rec["first_pay"] = old[src]["first_pay"]                 # ページのコピーには支払月が無いので、元のCSVの値を残す
        if src and old.get(src, {}).get("bill"):
            merged = dict(old[src]["bill"])
            merged.update(rec.get("bill") or {})                    # 分割払い：前の月のCSVの請求額も積み上げて残す
            rec["bill"] = merged
        if src:
            if src in data.memos:
                data.memos[nid] = data.memos[src]
            if src in data.manual:
                data.manual[nid] = data.manual[src]
            if src in data.settings.get("no_analysis", []):          # 「分析に加えない」も引き継ぐ
                data.settings["no_analysis"].append(nid)
        first_at = old.get(src, {}).get("imported_at") if src else None   # 取り込み直しで置き換えた明細は、最初に取り込んだ日時のまま
        if first_at == at:                                               # 同じ回の日時と重なったら、NEW にならないよう1秒ずらす
            first_at = first_at + ":00" if len(first_at) == 16 else first_at + "*"
        data.txns.append(dict(rec, id=nid, imported_at=first_at or at))
    for i in ids:
        data.memos.pop(i, None)
        data.manual.pop(i, None)
    if ids and data.settings.get("no_analysis"):
        data.settings["no_analysis"] = [i for i in data.settings["no_analysis"] if i not in ids]
    for r in plan["dup"]:
        rec = {k: v for k, v in r.items() if k != "from"}
        data.dups.append(dict(rec, id="d%d" % data.seq, dup_at=at))
        data.seq += 1
    st = plan.get("statement") or {}
    if st.get("total") is not None and st.get("pay_date"):             # 明細書CSVの今回ご請求金額を請求額の履歴へ
        ym = st["pay_date"][:7]
        if data.settings.get("billing_src", {}).get(plan["card"], {}).get(ym) != "pdf":
            set_billing_history(data, plan["card"], [{"ym": ym, "amount": st["total"]}], src="csv")
    nb = [x for x in data.settings.get("new_batches", []) if x != at] + [at]   # NEW：この回を記録（直近2回）
    data.settings["new_batches"] = nb[-NEW_BATCHES:]
    data.log.insert(0, {"at": at, "card": plan["card"], "file": plan["file"], "add": len(plan["add"]),
                        "removed": len(plan["remove"]), "dup": len(plan["dup"]), "err": len(plan["errors"])})


def restore_dup(data, dup_id):
    """ファイル内の重複で外した明細を戻す。以後そのキーは1件多く許可する。"""
    i = next((k for k, d in enumerate(data.dups) if d["id"] == dup_id), None)
    if i is None:
        return False
    d = data.dups.pop(i)
    k = txn_key(d)
    data.allow[k] = data.allow.get(k, 0) + 1
    rec = {kk: v for kk, v in d.items() if kk not in ("id", "dup_at")}
    data.txns.append(dict(rec, id="t%d" % data.seq, restored=True, imported_at=now_str()))
    data.seq += 1
    return True


def last_date(data, card):
    ds = [x["date"] for x in data.txns if x["card"] == card]
    return max(ds) if ds else None


# ── 分割払い（2回以上は支払月に按分） ─────────────────────
def pay_count(t):
    m = re.search(r"(\d+)\s*回", str(t.get("pay") or ""))
    return int(m.group(1)) if m else 1


def rule_pay_ym(t):
    """決まりどおりの1回目の支払月（楽天：ご利用月の翌月、イオン：10日締め・11日以降は翌々月）。"""
    ym = next_ym(ym_of(t["date"]))
    if t["card"] == "aeon" and int(t["date"][8:10]) > 10:
        ym = next_ym(ym)
    return ym


def first_pay_ym(t):
    """楽天：利用月の翌月27日。イオン：10日締め・翌月2日払い（11日以降は翌々月）。
       明細に1回目の支払月が書かれている場合（e-NAVIの分割払い）はそれを使う。"""
    if t.get("first_pay"):
        return t["first_pay"]
    ym = next_ym(ym_of(t["date"]))
    if t["card"] == "aeon" and int(t["date"][8:10]) > 10:
        ym = next_ym(ym)
    return ym


def ledger(data):
    """集計用の明細（分割払いを月々に按分したもの）。月々の行は、その請求のご利用月（支払月の1か月前）の日付にする
       （11月27日払いの分 → 2026-10-27）。支払日は pay_date、支払月は pay_ym に持つ。"""
    out = []
    for t in data.txns:
        n = pay_count(t)
        if n <= 1:
            out.append(t)
            continue
        ym, day = first_pay_ym(t), ("02" if t["card"] == "aeon" else "27")
        part = t["amount"] // n
        for k in range(1, n + 1):
            amt = t["amount"] - part * (n - 1) if k == 1 else part
            pd = pay_date(t["card"], ym)                         # 実際の支払日（土日はずらした日）
            out.append(dict(t, date="%s-%s" % (prev_ym(ym), day), amount=amt, pay_ym=ym, pay_date=pd,
                            split={"k": k, "n": n, "used": t["date"], "pay": pd}))
            ym = next_ym(ym)
    return out


# ── 期間・目標・繰越 ─────────────────────────────────
def months(data, today):
    """月ナビで行ける月：利用のある月〜今月（間の月も飛ばさない）。"""
    s = {ym_of(t["date"]) for t in ledger(data)}
    s.add(ym_of(today))
    lo, hi = min(s), max(s)
    out, ym = [], lo                      # 間の月も飛ばさずに並べる
    while ym <= hi:
        out.append(ym)
        ym = next_ym(ym)
    return out


def nav_month(data, today, ym, step):
    ms = months(data, today)
    cur = ym if ym in ms else (ym_of(today) if ym_of(today) in ms else ms[-1])
    i = min(len(ms) - 1, max(0, ms.index(cur) + step))
    return {"ym": ms[i], "has_prev": i > 0, "has_next": i < len(ms) - 1}


def actual(data, d_from, d_to, cats=None):
    """期間の利用額。cats を渡すとその区分だけ。"""
    tot = 0
    for t in ledger(data):
        if d_from <= t["date"] <= d_to and (cats is None or classify(data, t)["cat"] in cats):
            tot += t["amount"]
    return tot


def base_target(data, ym):
    s = data.settings
    return s["targets"].get(ym, s["default_target"])


def month_target(data, ym):
    """その月の全体の目標。月が替わったら繰越はリセットする（前の月の残り・超過は持ち越さない）。"""
    base = base_target(data, ym)
    return {"base": base, "carry": 0, "target": base}


def cat_base(data, ym, cat):
    """区分（または共同枠の名前）の、その月の目標。共同枠に入った区分は自分の目標を持たない（0）。"""
    s = data.settings
    g = find_group(data, cat)
    if g is not None:
        return group_base(data, ym, g)
    g2 = group_of(data, cat)
    if g2 is not None and not g2.get("sum"):            # 合算枠の区分は自分の予算を持つ
        return 0
    v = s["cat_targets"].get(ym, {}).get(cat)
    return v if v is not None else s["cat_default"].get(cat, 0)


# ── 共同枠（いくつかの区分で1つの予算を一緒に使う） ─────────────────────
def groups(data):
    return data.settings.get("budget_groups", [])


def find_group(data, name):
    return next((g for g in groups(data) if g["name"] == name), None)


def group_of(data, cat):
    """その区分が入っている共同枠（無ければ None）。"""
    return next((g for g in groups(data) if cat in g["members"]), None)


def group_members(data, g):
    return [c for c in data.settings["categories"] if c in g["members"]]


def group_default(data, g):
    """共同枠の毎月の初期値：比率があれば全体×比率、無ければ直接入れた金額。合算枠は入っている区分の初期値の合計。"""
    if g.get("sum"):
        return sum(data.settings["cat_default"].get(m, 0) for m in group_members(data, g))
    if g.get("ratio") is not None:
        return js_round(data.settings["default_target"] * float(g["ratio"]) / 100)
    return g.get("amount", 0)


def group_base(data, ym, g):
    v = data.settings["cat_targets"].get(ym, {}).get(g["name"])
    if v is None and g.get("sum"):                      # 合算枠：入っている区分のその月の目標の合計
        return sum(cat_base(data, ym, m) for m in group_members(data, g))
    return v if v is not None else group_default(data, g)


def group_ratio(data, g):
    """共同枠の比率（合算枠は入っている区分の比率の合計。どれにも比率が無ければ None）。"""
    if not g.get("sum"):
        return g.get("ratio")
    rs = [data.settings.get("cat_ratio", {}).get(m) for m in group_members(data, g)]
    rs = [r for r in rs if r is not None]
    if not rs:
        return None
    t = sum(float(r) for r in rs)
    return int(t) if t == int(t) else t


def analysis_units(data, cats=None):
    """分析の単位：区分1つ、または共同枠1つ（共同枠に入った区分は、まとめて1つにする）。
       戻り値: [{'key': 区分名か共同枠名, 'title', 'cats': 数える区分, 'group': 共同枠か}]"""
    out, seen = [], set()
    split = data.settings.get("analysis_split", []) if cats is None else []
    for c in (cats if cats is not None else analysis_cats(data)):
        g = group_of(data, c)
        if g and c in split:                         # 共同枠の内訳として、別のブロックで出す
            if c not in seen:
                seen.add(c)
                out.append({"key": c, "title": c, "cats": [c], "group": False, "member_of": g["name"]})
            continue
        key = g["name"] if g else c
        if key in seen:
            continue
        seen.add(key)
        out.append({"key": key, "title": key, "cats": [m for m in group_members(data, g) if m not in split] if g else [c],
                    "group": bool(g), "member_of": None, "sum": bool(g and g.get("sum"))})
        if g and split:                              # 共同枠全体の数字は、内訳の区分も含めて数える
            out[-1]["cats"] = group_members(data, g)
    return out


def unit_block(data, ym, today, unit, wk=None):
    """分析の単位1つ分のブロック（wk を渡すと週、無ければ月）。
       共同枠の内訳（member_of）は、共同枠の予算に対する割合と、共同枠全体の残りを出す。"""
    calc = (lambda cs: week_block(data, ym, today, cs, wk)) if wk is not None else (lambda cs: month_block(data, ym, today, cs))
    if not unit.get("member_of"):
        return calc(unit["cats"])
    g = find_group(data, unit["member_of"])
    G, own = calc(group_members(data, g)), calc(unit["cats"])
    out = dict(G)
    out.update(actual=own["actual"], pct=pct(own["actual"], G["target"]), group_actual=G["actual"],
               group_remain=G["remain"], member_of=g["name"])
    return out


def targets_for(data, ym, cats):
    """区分のまとまりの、その月の目標。共同枠は、入っている区分が1つでもあれば共同枠の目標を1回だけ数える。"""
    total, seen = 0, set()
    for c in cats:
        g = group_of(data, c)
        if g:
            if g["name"] not in seen:
                seen.add(g["name"])
                total += group_base(data, ym, g)
        else:
            total += cat_base(data, ym, c)
    return total


def cat_month_target(data, ym, cat):
    """その月の科目の目標。月が替わったら繰越はリセットする。"""
    base = cat_base(data, ym, cat)
    return {"base": base, "carry": 0, "target": base}


def ref_date(ym, today):
    a, b = month_range(ym)
    if today < a:
        return None
    return b if today > b else today


def weeks(data, ym, m_target, ref, cats=None):
    """月を週に分け、各週の目標（日割り＋前週の繰越）・実績・残り・達成率を返す。"""
    n = dim(ym)
    ws = []
    for d in range(1, n + 1):
        ds = "%s-%02d" % (ym, d)
        if d == 1 or js_dow(ds) == data.settings["week_start"]:
            ws.append({"start": ds, "end": ds, "days": 0})
        ws[-1]["end"] = ds
        ws[-1]["days"] += 1
    acc = 0
    for i, w in enumerate(ws):
        w["base"] = m_target - acc if i == len(ws) - 1 else js_round(m_target * w["days"] / n)
        acc += w["base"]
    for i, w in enumerate(ws):
        w["no"] = i + 1
        w["state"] = "future" if (ref is None or ref < w["start"]) else ("past" if ref > w["end"] else "cur")
        w["actual"] = actual(data, w["start"], w["end"], cats)
        prev = ws[i - 1] if i > 0 else None
        w["carry"] = (prev["target"] - prev["actual"]) if (data.settings["carry_week"] and prev and prev["state"] == "past") else 0
        w["target"] = w["base"] + w["carry"]
        w["remain"] = w["target"] - w["actual"]
        w["pct"] = pct(w["actual"], w["target"])
    return ws


def pct(used, target):
    if target > 0:
        return used / target * 100
    return PCT_ZERO_TARGET if used > 0 else 0


def month_summary(data, ym, today):
    """ダッシュボードの月間・今週・全週・カード別。"""
    mt = month_target(data, ym)
    a, b = month_range(ym)
    act = actual(data, a, b)
    ref = ref_date(ym, today)
    elapsed = int(ref[8:10]) if ref else 0
    ws = weeks(data, ym, mt["target"], ref)
    cur = next((w for w in ws if w["state"] == "cur"), ws[-1])
    led = [t for t in ledger(data) if a <= t["date"] <= b]
    by_card = [{"card": c, "sum": sum(t["amount"] for t in led if t["card"] == c),
                "n": sum(1 for t in led if t["card"] == c)} for c in CARDS]
    return dict(mt, actual=act, remain=mt["target"] - act, pct=pct(act, mt["target"]),
                ideal_pct=lag_day(ym, today) / dim(ym) * 100, ref=ref, weeks=ws, cur=cur, by_card=by_card)


def analysis_cats(data):
    s = data.settings
    return [c for c in s["analysis_cats"] if c in s["categories"]]


def default_week(data, ym, today):
    ws = weeks(data, ym, 0, ref_date(ym, today))
    for i, w in enumerate(ws):
        if w["state"] == "cur":
            return i
    return 0 if all(w["state"] == "future" for w in ws) else len(ws) - 1


def week_block(data, ym, today, cats, wk_index):
    """週間分析の1本分（科目1つ・共同枠1つ、または複数の合計）。"""
    base = target = targets_for(data, ym, cats)
    ref = ref_date(ym, today)
    ws = weeks(data, ym, target, ref, cats)
    w = ws[min(len(ws) - 1, max(0, wk_index))]
    ideal = None
    if w["state"] == "cur":
        ideal = (int(ref[8:10]) - int(w["start"][8:10]) + 1) / w["days"] * 100
    return dict(w, month_base=base, month_target=target, ideal_pct=ideal)


def month_block(data, ym, today, cats):
    """月間分析の1本分（科目1つ・共同枠1つ、または複数の合計）。"""
    base = target = targets_for(data, ym, cats)
    carry = 0
    ref = ref_date(ym, today)
    a, b = month_range(ym)
    act = actual(data, a, b, cats)
    state = "future" if ref is None else ("cur" if ref < b else "past")
    return {"base": base, "carry": carry, "target": target, "actual": act, "remain": target - act,
            "state": state, "pct": pct(act, target),
            "ideal_pct": lag_day(ym, today) / dim(ym) * 100 if state == "cur" else None}


def important(data, ym):
    a, b = month_range(ym)
    s = data.settings
    lst = [t for t in ledger(data) if a <= t["date"] <= b]
    tagged = [dict(t, level="最重要" if t["amount"] >= s["top"] else "重要") for t in lst if t["amount"] >= s["important"]]
    tagged.sort(key=lambda t: -t["amount"])
    largest = sorted(lst, key=lambda t: -t["amount"])[:5]
    return {"tagged": tagged, "largest": largest}


# ── レインボーバー ─────────────────────────────────────
def band_color(p):
    p = js_round(p)                      # 画面に出す％（四捨五入）で色を決める：100％はブラウン、101％からレッド
    if p >= OVER2_PCT:
        return FORBID2_COLOR
    if p > 100:
        return FORBID_COLOR
    for b in BANDS:
        if p < b["to"]:
            return b["color"]
    return BANDS[-1]["color"]


def bar_model(p):
    """バーの塗り分け。0〜100%は色帯、100%超は禁止エリア（100〜149%レッド、150%以上ダークレッド）。"""
    p = max(0, p)
    segs = [{"from": b["from"], "to": min(b["to"], p), "color": b["color"]} for b in BANDS if b["from"] < min(p, 100)]
    return {"segs": segs, "over": min(p, 150) if p > 100 else None, "beyond": p > 150,
            "over_level": 2 if p >= OVER2_PCT else (1 if p > 100 else 0)}


# ── 設定 ──────────────────────────────────────────
def rename_category(data, old, new):
    s = data.settings
    new = new.strip()
    if not new or new == old or new in s["categories"]:
        return False
    for k in list(s["cat_alias"]):
        if s["cat_alias"][k] == old:
            s["cat_alias"][k] = new
    if any(r["cat"] == old for r in RULES) and old not in s["cat_alias"]:
        s["cat_alias"][old] = new
    for r in data.custom_rules:
        if r["cat"] == old:
            r["cat"] = new
    for i in list(data.manual):
        if data.manual[i] == old:
            data.manual[i] = new
    s["categories"] = [new if c == old else c for c in s["categories"]]
    s["analysis_cats"] = [new if c == old else c for c in s["analysis_cats"]]
    if old in s["cat_default"]:
        s["cat_default"][new] = s["cat_default"].pop(old)
    for m in s["cat_targets"].values():
        if old in m:
            m[new] = m.pop(old)
    return True


def target_check(data):
    s = data.settings
    own = lambda c: group_of(data, c) is None or group_of(data, c).get("sum")      # 自分の予算を持つ区分
    total = sum(s["cat_default"].get(c, 0) for c in s["categories"] if own(c))
    total += sum(group_default(data, g) for g in groups(data) if not g.get("sum"))
    ratio = sum(v for c, v in s.get("cat_ratio", {}).items() if c in s["categories"] and own(c) and v is not None)
    ratio += sum(float(g["ratio"]) for g in groups(data) if g.get("ratio") is not None and not g.get("sum"))
    ratio = int(ratio) if ratio == int(ratio) else ratio
    return {"sum": total, "over": total > s["default_target"], "ratio_sum": ratio}


# 共同枠（2026-10-17）。比率の合計は 食費32＋消耗品費22＋光熱10＋交際8＋医療10＋衣料6＋嗜好品費6＋通信2＋コスメ2＋旅費交通費2＝100％
GROUPS_V1 = [
    {"name": "消耗品費", "ratio": 22, "members": ["Amazon", "日用品", "ドラッグストア", "事業経費"],
     "note": "特別枠・22%（Amazon・日用品・ドラッグストア・事業経費で共同）"},
    {"name": "旅費交通費", "ratio": 2, "members": ["交通費", "車両費"], "note": "230,000円×2%（交通費・車両費で共同）"},
    {"name": "嗜好品費", "ratio": 6, "members": ["嗜好品", "サブスク"], "note": "230,000円×6%（嗜好品・サブスクで共同）"}]


def apply_groups_v1(data):
    """共同枠を作り、入った区分の比率・初期値・備考を外す（共同枠の目標を一緒に使うため）。"""
    import copy as _copy
    s = data.settings
    gs = []
    for g in _copy.deepcopy(GROUPS_V1):
        g["members"] = [alias(data, m) for m in g["members"] if alias(data, m) in s["categories"]]
        gs.append(g)
        for m in g["members"]:
            for k in ("cat_ratio", "cat_default", "cat_note"):
                s.get(k, {}).pop(m, None)
    s["budget_groups"] = gs


# 2026-10-17 の予算表（区分は今の名前に当てはめた：水道光熱費→光熱費、衣料品費→衣料、旅費交通費→交通費）
BUDGET_V2_TOTAL = 230000
# 改訂版（2026-10-17）：特別枠4つを各22％、交際費を8％に
BUDGET_V2 = [("食費", 32, "230,000円×32%"),
             ("Amazon", 22, "消耗品費（Amazon）・特別枠・22%へ変更（4つ共通）"),
             ("日用品", 22, "消耗品費（日用品）・特別枠・22%へ変更（4つ共通）"),
             ("ドラッグストア", 22, "消耗品費（ドラッグストア）・特別枠・22%へ変更（4つ共通）"),
             ("光熱費", 10, "水道光熱費・230,000円×10%"), ("交際費", 8, "230,000円×8%（変更）"),
             ("医療費", 10, "230,000円×10%"), ("衣料", 6, "衣料品費・230,000円×6%"),
             ("嗜好品", 6, "230,000円×6%"), ("通信費", 2, "230,000円×2%"), ("コスメ", 2, "230,000円×2%"),
             ("交通費", 2, "旅費交通費・230,000円×2%")]


def recalc_ratio_targets(data):
    """比率を入れた区分の毎月の初期値を、全体の目標×比率（円未満四捨五入）で計算し直す。"""
    s = data.settings
    for c, r in s.get("cat_ratio", {}).items():
        if r is not None:
            s["cat_default"][c] = js_round(s["default_target"] * float(r) / 100)


def apply_budget_v2(data):
    """2026-10-17 の予算表を反映する（全体・比率・備考。比率の無い区分の初期値は外す）。"""
    s = data.settings
    s["default_target"] = BUDGET_V2_TOTAL
    s["cat_ratio"], s["cat_note"], s["cat_default"] = {}, {}, {}
    for c, r, note in BUDGET_V2:
        c = alias(data, c)
        if c in s["categories"]:
            s["cat_ratio"][c] = r
            if note:
                s["cat_note"][c] = note
    recalc_ratio_targets(data)


def update_settings(data, ym, action, p):
    """設定タブ・各分析タブからの変更をまとめて受ける。戻り値: (成功したか, 画面に出す文)"""
    s = data.settings

    def num(v):
        if v in (None, ""):
            return None
        try:
            return max(0, int(v))
        except (TypeError, ValueError):
            return None

    if action == "targets":
        ratios = p.get("ratios") or {}
        for k, v in ratios.items():                 # 比率（%）。空欄なら比率を使わず金額を直接入れる
            try:
                r = None if v in (None, "") else max(0.0, float(v))
            except (TypeError, ValueError):
                return False, "比率は数字で入れてください（%s）。" % k
            r = None if r is None else (int(r) if r == int(r) else r)
            g = find_group(data, k)
            if g is not None:
                if not g.get("sum"):                # 合算枠の比率は、入っている区分の比率の合計（ここでは入れない）
                    g["ratio"] = r
            elif r is None:
                s.setdefault("cat_ratio", {}).pop(k, None)
            else:
                s.setdefault("cat_ratio", {})[k] = r
        for k, v in (p.get("notes") or {}).items():
            v = (v or "").strip()
            g = find_group(data, k)
            if g is not None:
                g["note"] = v
            elif v:
                s.setdefault("cat_note", {})[k] = v
            else:
                s.setdefault("cat_note", {}).pop(k, None)
        for k, v in (p.get("defaults") or {}).items():
            g = find_group(data, k)
            if g is not None:                       # 共同枠：比率が無いときだけ金額を直接（合算枠は区分の合計なので入れない）
                if g.get("ratio") is None and not g.get("sum"):
                    g["amount"] = num(v) or 0
                continue
            gk = group_of(data, k)
            if k != "__all" and (k in s.get("cat_ratio", {}) or (gk is not None and not gk.get("sum"))):
                continue                            # 比率のある区分・共同枠の区分は、ここでは入れない
            v = num(v)
            if k == "__all":
                if v is not None:
                    s["default_target"] = v
            elif v is None:
                s["cat_default"].pop(k, None)
            else:
                s["cat_default"][k] = v
        for k, v in (p.get("month") or {}).items():
            v = num(v)
            if k == "__all":
                if v is None:
                    s["targets"].pop(ym, None)
                else:
                    s["targets"][ym] = v
            else:
                m = s["cat_targets"].setdefault(ym, {})
                if v is None:
                    m.pop(k, None)
                else:
                    m[k] = v
        recalc_ratio_targets(data)
        return True, "目標を保存しました。"
    if action == "month_target":            # ダッシュボードの「月間目標（基本）」
        v = num(p.get("value"))
        if v is None:
            return False, "金額を数字で入れてください。"
        s["targets"][ym] = v
        return True, "月間目標を保存しました。"
    if action == "cat_target":              # 週間・月間分析の各ブロックの「月間目標」
        v = num(p.get("value"))
        if v is None:
            return False, "金額を数字で入れてください。"
        s["cat_targets"].setdefault(ym, {})[p["cat"]] = v
        return True, "%sの月間目標を保存しました。" % p["cat"]
    if action == "carry":
        for k in ("carry_month", "carry_week"):
            if k in p:
                s[k] = bool(p[k])
        if p.get("carry_start"):
            s["carry_start"] = p["carry_start"]
        return True, "繰越の設定を変えました。"
    if action == "important":
        a, b = num(p.get("important")), num(p.get("top"))
        if a is None or b is None:
            return False, "金額を数字で入れてください。"
        if b < a:
            return False, "最重要の金額は、重要の金額以上にしてください。"
        s["important"], s["top"] = a, b
        return True, "重要タグの金額を保存しました。"
    if action == "week_start":
        s["week_start"] = 0 if int(p.get("value", 1)) == 0 else 1
        return True, "週の始まりを変えました。"
    if action == "theme":
        if p.get("value") in ("light", "dark"):
            s["theme"] = p["value"]
        return True, "表示を変えました。"
    if action == "analysis_toggle":
        c, on = p["cat"], bool(p.get("on"))
        ac = analysis_cats(data)
        s["analysis_cats"] = (ac + [c]) if on and c not in ac else [x for x in ac if x != c or on]
        return True, "分析に出す科目を変えました。"
    if action == "analysis_move":
        s["analysis_cats"] = _move(analysis_cats(data), int(p["index"]), int(p["dir"]))
        return True, "並び順を変えました。"
    if action == "category_move":
        s["categories"] = _move(s["categories"], int(p["index"]), int(p["dir"]))
        return True, "区分の並び順を変えました。"
    if action == "category_rename":
        if rename_category(data, p["old"], p["new"]):
            return True, "区分「%s」を「%s」に変えました。" % (p["old"], p["new"].strip())
        return False, "その名前は使えません（空欄か、同じ名前の区分があります）。"
    if action == "search_tag_add":
        v = (p.get("tag") or "").strip()
        if not v:
            return False, "検索する店名を入れてから押してください。"
        tags = s.setdefault("search_tags", [])
        if v not in tags:
            tags.append(v)
        return True, "タグ「%s」を追加しました。" % v
    if action == "search_tag_remove":
        s["search_tags"] = [x for x in s.get("search_tags", []) if x != p.get("tag")]
        return True, "タグ「%s」を外しました。" % p.get("tag")
    if action == "category_add":
        v = (p.get("name") or "").strip()
        if not v or v in s["categories"]:
            return False, "新しい区分の名前を入れてください（同じ名前は追加できません）。"
        s["categories"].append(v)
        return True, "区分「%s」を追加しました。ルールタブの区分の選択肢に出ます。" % v
    return False, "不明な操作です。"


def _move(arr, i, d):
    j = i + d
    if not (0 <= i < len(arr)) or not (0 <= j < len(arr)):
        return list(arr)
    a = list(arr)
    a[i], a[j] = a[j], a[i]
    return a


# ── 支払の予定（カレンダー・次回支払） ─────────────────────
PAY_DAY = {"rakuten": 27, "rakuten_visa": 27, "aeon": 2}


def pay_date(card, ym):
    """その月の支払日。土日なら次の月曜にずらす（祝日は未対応）。"""
    d = date(int(ym[:4]), int(ym[5:7]), PAY_DAY[card])
    while d.weekday() >= 5:
        d = date.fromordinal(d.toordinal() + 1)
    return d.isoformat()


def payments(data):
    """支払の予定を {支払日: {'total': 合計, 'by_card': {カード: 金額}}} で返す。
       1回払いは締め日のルールで支払月を決め、分割払いは回数で割って各支払月に置く。"""
    out = {}

    def add(card, ym, amt):
        d = pay_date(card, ym)
        e = out.setdefault(d, {"total": 0, "by_card": {}})
        e["total"] += amt
        e["by_card"][card] = e["by_card"].get(card, 0) + amt

    for t in data.txns:
        if t["card"] not in CARDS:                  # 現金は支払の予定に入れない
            continue
        bill = t.get("bill") or {}
        n = pay_count(t)
        if bill and n <= 1:                         # CSVの当月請求額がある1回払い：そのまま
            for ym, amt in bill.items():
                add(t["card"], ym, amt)
            continue
        ym = first_pay_ym(t)
        part = t["amount"] // n
        for k in range(1, n + 1):
            amt = t["amount"] - part * (n - 1) if k == 1 else part
            add(t["card"], ym, bill.get(ym, amt))   # 分割払い：CSVで分かった月は実際の請求額
            ym = next_ym(ym)
    return out


def next_payment(data, today):
    """今日以降でいちばん近い支払日と金額。カードごとの次回も返す。"""
    pays = payments(data)
    future = sorted(d for d, e in pays.items() if d >= today and e["total"] != 0)
    by_card = {}
    for c in CARDS:
        dc = next((d for d in future if pays[d]["by_card"].get(c)), None)
        by_card[c] = {"date": dc, "amount": pays[dc]["by_card"][c]} if dc else None
    if not future:
        return {"date": None, "total": 0, "by_card": {}, "each": by_card}
    d0 = future[0]
    return {"date": d0, "total": pays[d0]["total"], "by_card": pays[d0]["by_card"], "each": by_card}


def payment_month(data, ym):
    """カレンダー用：その月の支払日ごとの金額と、月の合計・カード別の合計。"""
    a, b = month_range(ym)
    days = {d: e for d, e in payments(data).items() if a <= d <= b}
    tot = {c: sum(e["by_card"].get(c, 0) for e in days.values()) for c in CARDS}
    return {"days": days, "total": sum(tot.values()), "by_card": tot, "n_days": len(days)}


# ── 先月・昨年との比較（週間分析・月間分析） ─────────────────
def has_data(data, ym):
    a, b = month_range(ym)
    return any(a <= t["date"] <= b for t in ledger(data))


def year_ago(ym):
    return "%d-%s" % (int(ym[:4]) - 1, ym[5:7])


def month_compare(data, ym, cats):
    """先月・昨年同月の利用額（データが無い月は None）。"""
    out = {}
    for k, m in (("prev", prev_ym(ym)), ("last_year", year_ago(ym))):
        out[k] = actual(data, *month_range(m), cats=cats) if has_data(data, m) else None
    return out


def week_compare(data, ym, cats, wk_no):
    """先月・昨年同月の「同じ第n週」の利用額（その月にデータが無い、または第n週が無ければ None）。"""
    out = {}
    for k, m in (("prev", prev_ym(ym)), ("last_year", year_ago(ym))):
        if not has_data(data, m):
            out[k] = None
            continue
        ws = weeks(data, m, 0, None)
        w = ws[wk_no - 1] if 0 < wk_no <= len(ws) else None
        out[k] = actual(data, w["start"], w["end"], cats) if w else None
    return out


# ── 利用日ごとの利用額（カレンダー） ─────────────────────
def daily_usage(data, ym):
    """{利用日: {'total': 合計, 'n': 件数, 'by_card': {カード: 金額}, 'items': [明細]}}。明細タブと同じ元の明細で数える。"""
    a, b = month_range(ym)
    out = {}
    for t in sorted(data.txns, key=lambda x: (x["date"], -x["amount"])):
        if not (a <= t["date"] <= b):
            continue
        e = out.setdefault(t["date"], {"total": 0, "n": 0, "by_card": {}, "items": []})
        e["total"] += t["amount"]
        e["n"] += 1
        e["by_card"][t["card"]] = e["by_card"].get(t["card"], 0) + t["amount"]
        e["items"].append(t)
    return out


def month_used(data, ym):
    """明細タブと同じ数え方（元の明細・利用日）での、その月の利用合計とカード別。"""
    a, b = month_range(ym)
    lst = [t for t in data.txns if a <= t["date"] <= b]
    return {"sum": sum(t["amount"] for t in lst), "n": len(lst),
            "by_card": {c: sum(t["amount"] for t in lst if t["card"] == c) for c in CARDS}}


def day_level(total):
    """カレンダーの1日の利用額の色分け：2万円超 'high'（赤）、1万円超 'mid'（ホワイトイエロー）、それ以外 'normal'。"""
    for limit, level in DAY_LEVELS:
        if total > limit:
            return level
    return "normal"


# ── 締め日ごとの集計（ダッシュボードの次回支払） ───────────────
CLOSING_DAY = {"rakuten": None, "rakuten_visa": None, "aeon": 10}       # None＝末日締め


def _shift_month(y, m, k):
    m += k
    while m > 12:
        m -= 12
        y += 1
    while m < 1:
        m += 12
        y -= 1
    return y, m


def cycle(card, ref, offset=0):
    """ref（日付）を含む締め期間から offset 期ずらした期間。
       楽天：1日〜末日（翌月27日払い）。イオン：11日〜翌月10日（その翌月2日払い）。"""
    y, m, d = int(ref[:4]), int(ref[5:7]), int(ref[8:10])
    cd = CLOSING_DAY[card]
    if cd is None:
        y, m = _shift_month(y, m, offset)
        ym = "%d-%02d" % (y, m)
        start, end = month_range(ym)
    else:
        if d <= cd:                          # 10日までは前の月の11日から始まる期間
            y, m = _shift_month(y, m, -1)
        y, m = _shift_month(y, m, offset)
        ey, em = _shift_month(y, m, 1)
        start, end = "%d-%02d-%02d" % (y, m, cd + 1), "%d-%02d-%02d" % (ey, em, cd)
    py, pm = _shift_month(int(end[:4]), int(end[5:7]), 1)
    return {"start": start, "end": end, "pay_date": pay_date(card, "%d-%02d" % (py, pm))}


def cycle_amount(data, card, start, end, pay_dt=None):
    """締め期間の金額：その期間に使った1回払いの合計 ＋ その支払日に払う分割払いの分。"""
    lst = [t for t in data.txns if t["card"] == card and start <= t["date"] <= end and pay_count(t) <= 1]
    inst = 0
    if pay_dt:
        for t in data.txns:
            n = pay_count(t)
            if t["card"] != card or n <= 1:
                continue
            ym, part = first_pay_ym(t), t["amount"] // n
            for k in range(1, n + 1):
                if pay_date(card, ym) == pay_dt:
                    inst += t["amount"] - part * (n - 1) if k == 1 else part
                ym = next_ym(ym)
    return {"amount": sum(t["amount"] for t in lst) + inst, "n": len(lst), "installment": inst}


def billing(data, today):
    """カードごとの「今月（締め前の期間）」「先月（締め済みの期間）」と、本日時点の次回支払。
       次回支払：先月の期間の支払日がまだ来ていなければそれ、来ていれば今月の期間（締め前で増えていく）。"""
    out, total = {}, 0
    pays = payments(data)
    for c in CARDS:
        cur, prev = cycle(c, today, 0), cycle(c, today, -1)
        for cy in (cur, prev):
            cy.update(cycle_amount(data, c, cy["start"], cy["end"], cy["pay_date"]))
            pym = cy["pay_date"][:7]
            if any(t["card"] == c and pym in (t.get("bill") or {}) for t in data.txns):
                cy["amount"] = pays.get(cy["pay_date"], {"by_card": {}})["by_card"].get(c, 0)   # 明細の支払月で足した請求額
                cy["exact"] = True
        nxt = dict(prev, closed=True) if prev["pay_date"] >= today else dict(cur, closed=False)
        out[c] = {"cur": cur, "prev": prev, "next": nxt}
        total += nxt["amount"]
    return {"cards": out, "next_total": total, "today": today}


# ── 食費1回分（カレンダー） ─────────────────────────────
def food_cats(data, cat="食費"):
    """食費として数える区分。食費が合算枠なら入っている区分すべて（食品購入費・外食）。"""
    g = find_group(data, cat)
    return group_members(data, g) if g else [alias(data, cat)]


def food_per_meal(data, today, days=60, meals=3, cat="食費"):
    """過去 days 日（今日を含む）の食費をすべて合計し、days で割り、さらに meals 回で割った金額。"""
    t0 = date.fromordinal(to_date(today).toordinal() - (days - 1)).isoformat()
    fc = food_cats(data, cat)
    total = sum(t["amount"] for t in data.txns if t0 <= t["date"] <= today and classify(data, t)["cat"] in fc)
    per_day = total / days                                  # 2人の1日の食費
    return {"value": js_round(total / days / meals), "total": total, "from": t0, "to": today, "days": days, "meals": meals,
            "per_day_2": js_round(per_day), "per_day_1": js_round(per_day / 2), "per_meal_1": js_round(per_day / 2 / meals),
            "per_30": js_round(total * 30 / days)}             # 30日で（60日なら合計の半分）


def use_days(data, d_from, d_to, cats):
    """その期間に、その科目を使った日数（同じ日に何件あっても1日。明細タブと同じ元の明細で数える）。"""
    return len({t["date"] for t in data.txns if d_from <= t["date"] <= d_to and t["amount"] > 0
                and classify(data, t)["cat"] in cats})


# ── 月ごとのコメント（月間分析） ───────────────────────────
TITLE_MAX = 20                                   # 月間分析の「タイトル」の文字数


def set_month_note(data, ym, text):
    """月のタイトル（20文字まで。超えた分は切る）。"""
    notes = data.settings.setdefault("month_notes", {})
    text = (text or "").strip()[:TITLE_MAX]
    if text:
        notes[ym] = text
    else:
        notes.pop(ym, None)


CAL_MEMO_MAX = 100                                # カレンダーのメモ（1行）の文字数


def set_cal_memo(data, ym, text):
    """カレンダーのメモ（月ごと・1行）。改行は空白にし、長すぎる分は切る。"""
    m = data.settings.setdefault("cal_memos", {})
    text = re.sub(r"\s+", " ", (text or "")).strip()[:CAL_MEMO_MAX]
    if text:
        m[ym] = text
    else:
        m.pop(ym, None)


def set_month_comment(data, ym, text):
    """月のコメント（長さの決まりなし）。"""
    c = data.settings.setdefault("month_comments", {})
    text = (text or "").strip()
    if text:
        c[ym] = text
    else:
        c.pop(ym, None)


# ── 請求額の履歴（e-NAVIの「ご請求額の履歴」など） ─────────────────
def plan_billing_history(data, card, items):
    """取り込む前の確認：月ごとに、今の値（あれば）と新しい値を並べる。"""
    have = data.settings.get("billing_history", {}).get(card, {})
    return [{"ym": x["ym"], "amount": x["amount"], "old": have.get(x["ym"])} for x in items]


def set_billing_history(data, card, items, src="copy"):
    """請求額の履歴を保存する。src：copy（ご請求額の履歴のコピペ）／pdf（請求書PDF）"""
    h = data.settings.setdefault("billing_history", {}).setdefault(card, {})
    s = data.settings.setdefault("billing_src", {}).setdefault(card, {})
    for x in items:
        h[x["ym"]] = x["amount"]
        s[x["ym"]] = src


def month_pay(data, ym, pays=None):
    """その月の引き落とし額（カード別）。請求額の履歴がある月はそれ、無い月は明細から計算した金額。"""
    pays = payments(data) if pays is None else pays
    a, b = month_range(ym)
    hist = data.settings.get("billing_history", {})
    by, src = {}, {}
    for c in CARDS:
        if ym in hist.get(c, {}):
            by[c] = hist[c][ym]
            src[c] = "pdf" if data.settings.get("billing_src", {}).get(c, {}).get(ym) == "pdf" else "history"
        else:
            by[c] = sum(e["by_card"].get(c, 0) for d, e in pays.items() if a <= d <= b)
            exact = any(t["card"] == c and ym in (t.get("bill") or {}) for t in data.txns)
            src[c] = "csv" if exact else "calc"
    return {"total": sum(by.values()), "by_card": by, "src": src}


# 月間分析で請求額を出す月のずれ（支払月 ＝ 表示する月 ＋ ずれ）。イオンは締め月（支払月の1か月前）に出す
BILL_VIEW_SHIFT = {"rakuten": 0, "rakuten_visa": 0, "aeon": 1}


def bills_for_month(data, ym):
    """月間分析：その月に出す各カードの請求額（請求書PDF・請求額の履歴の値）と、支払月・お支払日。"""
    out = {}
    for c in CARDS:
        pym = ym
        for _ in range(BILL_VIEW_SHIFT.get(c, 0)):
            pym = next_ym(pym)
        mp = month_pay(data, pym)
        out[c] = {"amount": mp["by_card"][c], "src": mp["src"][c], "pay_ym": pym, "pay_date": pay_date(c, pym)}
    return out


# ── 年間分析 ───────────────────────────────────────
def years(data, today):
    return sorted({m[:4] for m in months(data, today)})


def _cell(act, target, has, future, no_target=False):
    """達成表の1マス。状態：future（まだ来ていない）/ none（データ無し）/ notgt（目標なし）/ ok"""
    if future:
        return {"state": "future", "act": 0}
    if not has:
        return {"state": "none", "act": 0}
    if no_target or target <= 0:
        return {"state": "notgt", "act": act}
    p = act / target * 100
    return {"state": "ok", "act": act, "target": target, "pct": p, "color": band_color(p), "over": js_round(p) > 100, "over2": js_round(p) >= OVER2_PCT}


def _pay_fields(data, ym, pays):
    mp = month_pay(data, ym, pays)
    return {"pay": mp["total"], "pay_by_card": mp["by_card"], "pay_src": mp["src"],
            "pay_history": any(v == "history" for v in mp["src"].values())}


def key_cats(data, key):
    """分析の単位の名前 → 数える区分（共同枠なら入っている区分すべて）。"""
    g = find_group(data, key)
    return group_members(data, g) if g else [key]


def year_summary(data, year, today):
    """年間分析：1〜12月の予算の達成（全体・達成表の行）、支払額（引き落とし）、カード別の利用額、科目別の推移。
       共同枠は1つの行・1つの単位として目標と比べ、入っている区分は金額だけを出す（member）。"""
    units = analysis_units(data)
    unit_keys = [u["key"] for u in units]
    table_cats = [alias(data, c) for c in YEAR_TABLE_CATS if alias(data, c) in data.settings["categories"]]
    rows, seen = [], set()                               # 達成表の行（共同枠の行の下に、入っている区分を並べる）
    for c in table_cats:
        g = group_of(data, c)
        if g:
            if g["name"] in seen:
                continue
            seen.add(g["name"])
            rows.append({"type": "group", "key": g["name"]})
            rows[-1]["sum"] = bool(g.get("sum"))
            rows += [{"type": "member", "key": m, "group": g["name"], "sum": bool(g.get("sum"))} for m in group_members(data, g)]
        else:
            rows.append({"type": "cat", "key": c})
    all_keys = list(dict.fromkeys(unit_keys + [r["key"] for r in rows]))
    pays = payments(data)
    led = ledger(data)
    out_m = []
    for m in range(1, 13):
        ym = "%s-%02d" % (year, m)
        a, b = month_range(ym)
        has = any(a <= t["date"] <= b for t in led)
        future = ym > ym_of(today)
        closed = ym < ym_of(today)
        mt = month_target(data, ym)["target"] if has else base_target(data, ym)
        act = actual(data, a, b) if has else 0
        row = {"ym": ym, "has": has, "future": future, "closed": closed,
               "total": _cell(act, mt, has, future), "act": act, "target": mt,
               "use_by_card": {c: sum(t["amount"] for t in led if t["card"] == c and a <= t["date"] <= b) for c in CARDS},
               **_pay_fields(data, ym, pays),
               "cats": {}}
        for k in all_keys:
            member = find_group(data, k) is None and group_of(data, k) is not None
            tg = 0 if member else cat_base(data, ym, k)
            ca = actual(data, a, b, key_cats(data, k)) if has else 0
            cell = dict(_cell(ca, tg, has, future, no_target=(tg == 0)), base=tg, member=member)
            cell["over_amt"] = max(0, ca - tg) if cell["state"] == "ok" else 0      # 目標を超えた額（超えていなければ0）
            row["cats"][k] = cell
        row["budget"] = base_target(data, ym)                                       # 全体の予算（グラフの点線）
        use_sum = sum(row["use_by_card"].values())
        row["over_use"] = max(0, use_sum - row["budget"]) if has else 0
        row["over_pay"] = max(0, row["pay"] - row["budget"]) if row["pay"] else 0
        out_m.append(row)
    has_m = [r for r in out_m if r["has"]]
    closed_m = [r for r in has_m if r["closed"]]

    def year_cell(acts, tgts):
        tot = sum(acts)
        tg = sum(t for t in tgts if t > 0)
        return {"act": tot, "target": tg, "pct": tot / tg * 100 if tg > 0 else None}

    totals = {"total": year_cell([r["act"] for r in has_m], [r["target"] for r in has_m]),
              "cats": {k: year_cell([r["cats"][k]["act"] for r in has_m],
                                    [r["cats"][k].get("target", 0) for r in has_m if r["cats"][k]["state"] == "ok"]) for k in all_keys},
              "pay": sum(r["pay"] for r in out_m)}
    s = data.settings                                    # 達成表の右端「月目標」：設定タブで入れた月の目標額
    totals["total"]["month_target"] = s["default_target"]
    for k in all_keys:
        g = find_group(data, k)
        gk = group_of(data, k)
        totals["cats"][k]["month_target"] = group_default(data, g) if g else (0 if gk and not gk.get("sum") else s["cat_default"].get(k, 0))
        totals["cats"][k]["member"] = g is None and group_of(data, k) is not None
    best = max(has_m, key=lambda r: r["act"]) if has_m else None
    kpi = {"cat_avg": {k: js_round(totals["cats"][k]["act"] / len(has_m)) if has_m else 0 for k in unit_keys},
           "act": totals["total"]["act"], "target": totals["total"]["target"], "n_months": len(has_m),
           "kept": sum(1 for r in closed_m if r["act"] <= r["target"]), "n_closed": len(closed_m),
           "best": {"ym": best["ym"], "act": best["act"]} if best else None,
           "avg": js_round(totals["total"]["act"] / len(has_m)) if has_m else 0}
    return {"year": year, "cats": unit_keys, "units": units, "table_cats": [r["key"] for r in rows], "table_rows": rows,
            "months": out_m, "totals": totals, "kpi": kpi, "budget": base_target(data, "%s-01" % year)}


def bill_verdict(total, budget):
    """請求額の合計と予算（全体の月間目標）を比べる。予算以下なら 'good'、超えたら 'bad'。どちらかが無ければ None。"""
    if total is None or not budget or budget <= 0:
        return None
    return "good" if total <= budget else "bad"


def statements(data, today):
    """ダッシュボード：カードごとに、今月（締め前）の利用額、先月の請求額（今日の前の月に払った分）、
       次回支払（今月払う分）。請求額は請求書PDF・明細書CSVで取り込んだものだけ（無ければ None）。"""
    hist = data.settings.get("billing_history", {})
    this_ym, prev = ym_of(today), prev_ym(ym_of(today))
    prev2 = prev_ym(prev)
    out, used = {}, 0
    for c in CARDS:
        cur = cycle(c, today, 0)
        amt = sum(t["amount"] for t in data.txns if t["card"] == c and cur["start"] <= t["date"] <= cur["end"] and pay_count(t) <= 1)
        used += amt
        shift = BILL_VIEW_SHIFT.get(c, 0)                       # イオンは締め月（支払月の1か月前）で数える

        def pay_ym(label_ym):
            y = label_ym
            for _ in range(shift):
                y = next_ym(y)
            return y
        pp, pn, pp2 = pay_ym(prev), pay_ym(this_ym), pay_ym(prev2)
        out[c] = {"cur": dict(cur, amount=amt),
                  "prev2": {"ym": prev2, "amount": hist.get(c, {}).get(pp2), "pay_date": pay_date(c, pp2)},
                  "prev": {"ym": prev, "amount": hist.get(c, {}).get(pp), "pay_date": pay_date(c, pp)},
                  "next": {"ym": this_ym, "amount": hist.get(c, {}).get(pn), "pay_date": pay_date(c, pn)}}
    budget = base_target(data, this_ym)
    return {"cards": out, "today_used": used, "budget": budget, "remain": budget - used, "today": today}


def rolling_avg(data, today, cats):
    """確定した直近12か月（今月の前の月まで）の科目ごとの月平均。平均はデータのある月の数で割る。"""
    end = prev_ym(ym_of(today))
    start = end
    for _ in range(11):
        start = prev_ym(start)
    yms, ym = [], start
    while ym <= end:
        yms.append(ym)
        ym = next_ym(ym)
    with_data = [m for m in yms if has_data(data, m)]
    n = len(with_data)
    totals = {c: sum(actual(data, *month_range(m), cats=key_cats(data, c)) for m in with_data) for c in cats}
    return {"from": start, "to": end, "n": n, "total": totals,
            "avg": {c: js_round(totals[c] / n) if n else 0 for c in cats}}


# ── スキャン（画面キャプチャ）で読み取った行をまとめる ─────────────────
def _scan_key(r):
    return (str(r.get("date", "")).strip(), unicodedata.normalize("NFKC", str(r.get("shop", ""))).replace(" ", ""),
            str(r.get("amount")), str(r.get("pay", "")).strip(), str(r.get("times")))


def merge_scan_rows(have, new):
    """これまでのスキャンの行（have）に、新しいスキャンの行（new）を足す。
       スクロールして撮り直すと同じ行が重なって写るので、同じ内容の行は「1回のスキャンに写った件数」の
       多い方だけ残す（同じ日に同じ店・同じ金額を本当に2回使った行は、1回のスキャンに2行写るので残る）。"""
    from collections import Counter
    hc, nc = Counter(_scan_key(r) for r in have), Counter(_scan_key(r) for r in new)
    out = list(have)
    added = 0
    seen = Counter()
    for r in new:
        k = _scan_key(r)
        seen[k] += 1
        if seen[k] > hc.get(k, 0):                # これまでより多く写っている分だけ足す
            out.append(r)
            added += 1
    return out, added


# ── スキャンの店名の読み違いを直す ─────────────────────────────
def _dist1(a, b):
    """2つの文字列が「1文字の違い（置き換え・抜け・余分）」以内なら True。"""
    if a == b:
        return True
    la, lb = len(a), len(b)
    if abs(la - lb) > 1:
        return False
    if la == lb:
        return sum(1 for x, y in zip(a, b) if x != y) == 1
    s, l = (a, b) if la < lb else (b, a)
    for i in range(len(l)):
        if l[:i] + l[i + 1:] == s:
            return True
    return False


def fix_scan_shops(data, rows, card="rakuten"):
    """スキャンで読んだ行の店名を直す。戻り値: (直した行, [(元の店名, 直した店名), …])
       ①設定の置き換え表（scan_fixes：大文字小文字を区別しない）
       ②取り込み済みの店名（正規化したもの）と1文字だけ違うなら、取り込み済みの表記に合わせる（5文字以上の店名だけ）。"""
    fixes = data.settings.get("scan_fixes", {})
    exact = data.settings.get("scan_fixes_exact", {}).get(card, {})    # 手で直して覚えた読み違い（店名まるごと）
    known = {}
    for t in data.txns:
        if t["card"] == card:
            known.setdefault(t["shop"], t.get("shop_raw") or t["shop"])
    out, changed = [], []
    for r in rows:
        shop = str(r.get("shop") or "")
        new = exact.get(_exact_key(shop), shop)
        for wrong, right in fixes.items():
            new = re.sub(re.escape(wrong), right, new, flags=re.I)
        ns = norm_shop(new)
        if ns not in known and len(ns) >= 5:
            near = [k for k in known if _dist1(ns, k)]
            if len(near) == 1:                       # 似た店名が1つだけなら、それに合わせる
                new = known[near[0]]
        if new != shop:
            changed.append((shop, new))
            r = dict(r, shop=new)
        out.append(r)
    return out, changed


# ── 明細を手で直す ───────────────────────────────────────
def _exact_key(s):
    return unicodedata.normalize("NFKC", str(s or "")).replace(" ", "").strip()


def edit_txn(data, txn_id, shop=None, amount=None):
    """明細の店名・金額を手で直す。戻り値: (直した明細, 覚えた読み違い or None)。
       スキャンで取り込んだ明細の店名を直したときは、元の読み（店名まるごと）→ 直した店名 を覚える。"""
    t = next((x for x in data.txns if x["id"] == txn_id), None)
    if t is None:
        raise ValueError("その明細が見つかりません。")
    learned = None
    if shop is not None:
        shop = str(shop).strip()
        if not shop:
            raise ValueError("店名を入れてください。")
        old_raw = t.get("shop_raw") or t["shop"]
        if shop != old_raw:
            if str(t.get("file", "")).startswith("スキャン"):
                ex = data.settings.setdefault("scan_fixes_exact", {}).setdefault(t["card"], {})
                ex[_exact_key(old_raw)] = shop
                learned = (old_raw, shop)
            t["shop_raw"], t["shop"] = shop, norm_shop(shop)
            t["edited"] = True
    if amount is not None:
        v = csv_loader.amount(str(amount))
        if v is None:
            raise ValueError("金額を数字で入れてください。")
        if v != t["amount"]:
            t["amount"], t["edited"] = v, True
            t.pop("bill", None)                         # 請求額（CSVの当月請求額）は元の金額のものなので外す
    return t, learned


# ── 過去比較（今年・去年・一昨年） ─────────────────────────────
PAST_CATS = ["食費", "Amazon", "嗜好品", "日用品"]


def past_compare(data, base_year, n_years=3, cats=None, today=None):
    """base_year から n_years 年さかのぼって、月別の利用額（データの無い月は None）と、今年の目標を返す。
       比べやすいよう、各年について「前の年と同じ月どうし」の合計と増減も出す。
       増減は締まった月だけで比べる（途中の今月を、去年のまる1か月と比べないため）。"""
    this_ym = ym_of(today) if today else "9999-12"
    cats = [alias(data, c) for c in (cats or PAST_CATS)]
    units = analysis_units(data, [c for c in cats if c in data.settings["categories"]])   # 共同枠はまとめて1つ
    years = [str(int(base_year) - i) for i in range(n_years)]

    def series(year, cs):
        vals = []
        for m in range(1, 13):
            ym = "%s-%02d" % (year, m)
            vals.append(actual(data, *month_range(ym), cats=cs) if has_data(data, ym) else None)
        return vals

    def block(cs, target_fn):
        s = {y: series(y, cs) for y in years}
        tgt = [target_fn("%s-%02d" % (base_year, m)) for m in range(1, 13)]
        cmp = {}
        for i, y in enumerate(years[:-1]):
            p = years[i + 1]
            both = [k for k in range(12) if s[y][k] is not None and s[p][k] is not None
                    and "%s-%02d" % (y, k + 1) < this_ym]
            a, b = sum(s[y][k] for k in both), sum(s[p][k] for k in both)
            cmp[y] = {"vs": p, "months": [k + 1 for k in both], "this": a, "prev": b, "diff": a - b,
                      "rate": (a - b) / b * 100 if b else None}
        totals = {y: sum(v for v in s[y] if v is not None) for y in years}
        return {"series": s, "target": tgt, "compare": cmp, "totals": totals}

    out = {"years": years, "base_year": str(base_year),
           "total": block(None, lambda ym: base_target(data, ym)),
           "cats": {u["key"]: block(u["cats"], lambda ym, k=u["key"]: cat_base(data, ym, k)) for u in units},
           "cat_order": [u["key"] for u in units]}
    return out


# ── ルールタブの店名の検索 ─────────────────────────────────
# カレンダーの「食品購入額」で数えるスーパー（2026-10-22）
FOOD_SHOPS = ["ヤマダストア-ニシノミヤテン", "阪神・にしのみや", "ビツグビーンズ アシヤテ", "ライフ シユクガワテン",
              "ダイエー エスエム", "イカリ"]
SEARCH_SHORT_RATIO = 0.7                          # 店名が検索語の7割以上の長さなら、短くても同じ店とみなす
_DASHES = re.compile(r"[-‐‑‒–—―−ー－ｰ﹣⁃]")


_SMALL_KANA = str.maketrans("ァィゥェォッャュョヮヵヶぁぃぅぇぉっゃゅょゎ", "アイウエオツヤユヨワカケあいうえおつやゆよわ")


def _search_norm(s):
    """検索用にそろえる：全角半角・大文字小文字・空白、横棒の文字の違い（- ‐ － ー ― など）、小さいカナと大きいカナを同じにする。"""
    t = unicodedata.normalize("NFKC", str(s or "")).lower().translate(_SMALL_KANA)
    return _DASHES.sub("-", re.sub(r"\s+", "", t))


def search_txns(data, q, card="all", limit=300, d_from=None, d_to=None):
    """店名に q を含む明細（新しい順）。d_from〜d_to（'YYYY-MM-DD'）で期間を絞れる。"""
    key = _search_norm(q)
    if not key:
        return []
    def match(t):
        names = [_search_norm(t["shop"]), _search_norm(t.get("shop_raw") or "")]
        for n in names:
            if key in n:
                return True
            if n and len(n) >= len(key) * SEARCH_SHORT_RATIO and n in key:   # 端が切れて短くなった店名
                return True
        return False

    hit = [t for t in data.txns if (card == "all" or t["card"] == card)
           and (d_from is None or t["date"] >= d_from) and (d_to is None or t["date"] <= d_to) and match(t)]
    hit.sort(key=lambda t: (t["date"], t["amount"]), reverse=True)
    return hit[:limit]


def month_plain(data, ym, today):
    """月間分析の「月間」：前の月からの繰越を入れず、設定の月の目標（その月だけの目標があればそれ）で見る。"""
    a, b = month_range(ym)
    target = base_target(data, ym)
    act = actual(data, a, b)
    p = pct(act, target)
    ref = ref_date(ym, today)
    elapsed = int(ref[8:10]) if ref else 0
    by_card = {c: 0 for c in CARDS}
    for t in month_ledger(data, ym):
        by_card[t["card"]] = by_card.get(t["card"], 0) + t["amount"]
    if not by_card.get(CASH):
        by_card.pop(CASH, None)
    return {"target": target, "actual": act, "remain": target - act, "pct": p, "color": band_color(p),
            "ideal_pct": lag_day(ym, today) / dim(ym) * 100, "by_card": by_card, "cmp": month_compare(data, ym, None),
            "verdict": usage_verdict(act, target)}


def usage_verdict(act, target):
    """月間の利用額を月間目標と比べた評価。目標が無ければ None。good：目標以下、bad：超えた（over は超えた額）。"""
    if not target or target <= 0:
        return None
    return {"key": "good" if act <= target else "bad", "target": target, "over": max(0, act - target)}


def per_day_left(remain, ym, today):
    """残りを、今月の残り日数（今日を含む。ヘッダーの「残り○日」と同じ）で割った「1日あたり使える額」。締まった月・まだの月は None。
       （11/15 なら 15日〜30日の16日）"""
    a, b = month_range(ym)
    if not (a <= today <= b):
        return None
    days = days_left(today)
    return {"days": days, "per_day": js_round(remain / days) if remain > 0 else 0, "over": remain <= 0}


PER_DAY_UNITS = ["食費", "消耗品費"]               # 「あと○円/日」を出す科目（ほかは出さない。月間は別に出す）


def by_unit(data, txns):
    """勘定科目別の利用額を、設定タブの表記（共同枠はまとめて1つ）で集計する。"""
    m = {}
    for g in by_category(data, txns):
        grp = group_of(data, g["cat"])
        key = grp["name"] if grp else g["cat"]
        e = m.setdefault(key, {"cat": key, "n": 0, "sum": 0, "members": []})
        e["n"] += g["n"]
        e["sum"] += g["sum"]
        if grp:
            e["members"].append(g["cat"])
    return sorted(m.values(), key=lambda g: (g["cat"] == UNCAT, -g["sum"]))


def days_left(today):
    """今月の残り日数（今日を含む）。「あと○円/日」の割る日数と同じ。"""
    b = month_range(ym_of(today))[1]
    return (to_date(b) - to_date(today)).days + 1


def food_shop_avg(data, ym, shops=None):
    """その月に、決めたスーパーで1回あたりいくら使ったか。戻り値: {avg, total, n（回数）, days（日数）, by_shop}
       店名の照合は店名の検索と同じ（横棒の文字の違い・端の切れも吸収）。"""
    shops = shops if shops is not None else data.settings.get("food_shops", FOOD_SHOPS)
    a, b = month_range(ym)
    hits, by_shop = {}, {}
    for s in shops:
        for t in search_txns(data, s, d_from=a, d_to=b, limit=100000):
            if t["amount"] > 0 and t["id"] not in hits:
                hits[t["id"]] = t
                by_shop[s] = by_shop.get(s, 0) + t["amount"]
    lst = list(hits.values())
    total = sum(t["amount"] for t in lst)
    return {"avg": js_round(total / len(lst)) if lst else 0, "total": total, "n": len(lst),
            "days": len({t["date"] for t in lst}), "by_shop": by_shop, "shops": shops}


def food_amount(data, txns, cat="食費"):
    """明細のうち、食費の区分（手動の区分も含む）の合計。0なら食費を使っていない。"""
    fc = food_cats(data, cat)
    return sum(t["amount"] for t in txns if t["amount"] > 0 and classify(data, t)["cat"] in fc)


# ── AI分析（数字はすべてここで計算し、AI には読み解きだけを頼む） ─────────────
AI_HABITS = {"デリバリー": ["ウーバーイーツ", "出前館", "ウ-バ-イ-ツ"],
             "タクシー": ["ゴーアプリ", "ゴ-アプリ", "タクシ", "ﾀｸｼ"],
             "コンビニ": ["セブン", "ファミリーマート", "ローソン", "ミニストップ"],
             "カフェ": ["タリーズ", "タリ-ズ", "スターバックス", "ドトール", "コメダ"]}
AI_SMALL = 1500                     # 少額とみなす1回の金額
AI_SMALL_COUNT = 4                  # 少額の積み重ねとみなす回数（その月に同じ店で）


def _month_list(ym, n):
    out, m = [], ym
    for _ in range(n):
        m = prev_ym(m)
        out.append(m)
    return out                                       # 先月、2か月前、3か月前…


def ai_facts(data, ym, today, max_txns=400):
    """AI分析に渡す事実（すべて確かな数字）。"""
    a, b = month_range(ym)
    txns = sorted([t for t in data.txns if a <= t["date"] <= b and t["amount"] != 0], key=lambda t: t["date"])
    plain = month_plain(data, ym, today)
    prevs = _month_list(ym, 3)
    units_out = []
    for u in analysis_units(data, display_order(data)):
        act = actual(data, a, b, u["cats"])
        tg = cat_base(data, ym, u["key"])
        hist = [actual(data, *month_range(m), cats=u["cats"]) if has_data(data, m) else None for m in prevs]
        known = [v for v in hist if v is not None]
        if act == 0 and tg == 0 and not any(known):
            continue
        shops = {}
        for t in txns:
            if classify(data, t)["cat"] in u["cats"]:
                e = shops.setdefault(t["shop"], {"shop": t["shop"], "n": 0, "sum": 0})
                e["n"] += 1
                e["sum"] += t["amount"]
        top = sorted(shops.values(), key=lambda e: -e["sum"])[:5]
        units_out.append({"name": u["key"], "members": u["cats"] if u["group"] else None, "target": tg, "actual": act,
                          "pct": round(act / tg * 100) if tg > 0 else None, "remain": tg - act if tg > 0 else None,
                          "prev_month": hist[0], "avg_3m": js_round(sum(known) / len(known)) if known else None,
                          "history_3m": dict(zip(prevs, hist)), "top_shops": top})
    by_shop = {}
    for t in txns:
        e = by_shop.setdefault(t["shop"], {"shop": t["shop"], "n": 0, "sum": 0, "cat": classify(data, t)["cat"]})
        e["n"] += 1
        e["sum"] += t["amount"]
    small = [dict(e, avg=js_round(e["sum"] / e["n"])) for e in by_shop.values()
             if e["n"] >= AI_SMALL_COUNT and e["sum"] / e["n"] <= AI_SMALL]
    same_day = {}
    for t in txns:
        k = (t["date"], t["shop"])
        same_day.setdefault(k, []).append(t["amount"])
    repeats = [{"date": d, "shop": s, "n": len(v), "sum": sum(v)} for (d, s), v in same_day.items() if len(v) >= 2]
    high = [{"date": t["date"], "shop": t["shop"], "amount": t["amount"], "cat": classify(data, t)["cat"]}
            for t in txns if t["amount"] >= data.settings.get("important", 30000)]
    recurring = []                                   # 先月・2か月前にも同じ店・同じ金額で出てくる（定期の支払いらしい）
    for t in txns:
        hits = 0
        for m in prevs[:2]:
            ma, mb = month_range(m)
            if any(x["shop"] == t["shop"] and x["amount"] == t["amount"] and ma <= x["date"] <= mb for x in data.txns):
                hits += 1
        if hits >= 1 or classify(data, t)["cat"] == alias(data, "サブスク"):
            recurring.append({"shop": t["shop"], "amount": t["amount"], "cat": classify(data, t)["cat"], "months_seen": hits + 1})
    habits = {}
    for name, words in AI_HABITS.items():
        lst = [t for t in txns if any(_search_norm(w) in _search_norm(t["shop"] + (t.get("shop_raw") or "")) for w in words)]
        if lst:
            prev = [t for t in data.txns if any(_search_norm(w) in _search_norm(t["shop"] + (t.get("shop_raw") or ""))
                                                 for w in words) and month_range(prevs[0])[0] <= t["date"] <= month_range(prevs[0])[1]]
            habits[name] = {"n": len(lst), "sum": sum(t["amount"] for t in lst), "prev_n": len(prev), "prev_sum": sum(t["amount"] for t in prev)}
    ref = ref_date(ym, today)
    notes = {"title": data.settings.get("month_notes", {}).get(ym, ""), "comment": data.settings.get("month_comments", {}).get(ym, ""),
             "calendar_memo": data.settings.get("cal_memos", {}).get(ym, ""),
             "memos": [{"date": t["date"], "shop": t["shop"], "amount": t["amount"], "memo": data.memos[t["id"]]}
                       for t in txns if t["id"] in data.memos]}
    return {"month": ym, "today": today, "state": "締まった月" if ref and ref == b and today > b else ("途中の月" if ref else "まだ始まっていない月"),
            "days_in_month": dim(ym), "days_passed": int(ref[8:10]) if ref else 0,
            "total": {"target": plain["target"], "actual": plain["actual"], "remain": plain["remain"], "pct": round(plain["pct"]),
                      "prev_month": actual(data, *month_range(prevs[0])) if has_data(data, prevs[0]) else None},
            "units": units_out, "small_frequent": sorted(small, key=lambda e: -e["sum"]), "same_day_repeats": repeats,
            "high_amount": high, "recurring": recurring, "habits": habits, "notes": notes,
            "transactions": [{"date": t["date"], "shop": t["shop"], "amount": t["amount"], "cat": classify(data, t)["cat"],
                              "card": CARD_NAMES.get(t["card"], t["card"])} for t in txns[:max_txns]], "n_transactions": len(txns)}


def save_ai_report(data, ym, report, facts, at=None, model=""):
    data.settings.setdefault("ai_reports", {})[ym] = {"at": at or now_str(), "model": model, "report": report,
                                                      "facts": {k: facts[k] for k in ("total", "units", "habits", "state")}}


def month_ledger(data, ym, card="all"):
    """その月の明細（分割払いは、その月に支払う分の行。月間分析の「利用」と合計が一致する）。"""
    a, b = month_range(ym)
    return [t for t in ledger(data) if a <= t["date"] <= b and (card == "all" or t["card"] == card)]


def food_days_avg(data, ym):
    """カレンダーで🛒が出る日（食費を使った日）の食費の合計を、その日数で割る（1回の買い物の平均）。"""
    days = daily_usage(data, ym)
    foods = [food_amount(data, e["items"]) for e in days.values()]
    foods = [v for v in foods if v > 0]
    return {"avg": js_round(sum(foods) / len(foods)) if foods else 0, "total": sum(foods), "n": len(foods)}


def open_pay_ym(card, today):
    """今いちばん新しい（まだ締まっていない）支払月。楽天は今月の利用→翌月、イオンは11日以降→翌々月。"""
    return first_pay_ym({"card": card, "date": today})


def statement_rows(data, card, pay_ym):
    """カード会社の明細ページと同じ一覧：その支払月の1回払い（利用日の新しい順）と、分割払い（その月の回）。
       合計は 1回払いの利用金額 ＋ 分割払いのその月の支払額（請求額と同じ数え方）。"""
    one = [t for t in data.txns if t["card"] == card and t["amount"] != 0 and pay_count(t) <= 1 and first_pay_ym(t) == pay_ym]
    order = {t["id"]: i for i, t in enumerate(data.txns)}
    # 利用日の新しい順。同じ日は、取り込んだページ・CSVでの並び順（seq）のとおり
    one = sorted(one, key=lambda t: (-int(t["date"].replace("-", "")), t.get("seq", 10 ** 6), order[t["id"]]))
    byid = {t["id"]: t for t in data.txns}
    inst = []
    for p in ledger(data):
        if p["card"] == card and p.get("split") and p["pay_ym"] == pay_ym:
            o = byid.get(p["id"], p)
            inst.append({"txn": o, "part": p["amount"], "k": p["split"]["k"], "n": p["split"]["n"], "used": p["split"]["used"]})
    inst.sort(key=lambda x: x["used"], reverse=True)
    total = sum(t["amount"] for t in one) + sum(x["part"] for x in inst)
    return {"one": one, "inst": inst, "total": total, "n": len(one) + len(inst),
            "one_sum": sum(t["amount"] for t in one), "inst_sum": sum(x["part"] for x in inst)}


def statement_months(data, card, today):
    """一覧で選べる支払月（取り込んだ明細のある月と、今いちばん新しい支払月）。新しい順。"""
    yms = {first_pay_ym(t) for t in data.txns if t["card"] == card and pay_count(t) <= 1}
    yms |= {p["pay_ym"] for p in ledger(data) if p["card"] == card and p.get("split")}
    yms.add(open_pay_ym(card, today))
    return sorted(yms, reverse=True)


def compare_statement(data, card, pay_ym, recs, pay_total=None):
    """ページの1回払い（recs）と、アプリの一覧（その支払月の1回払い）を突き合わせる。
       同じ明細の目安は「利用日・店名（検索と同じそろえ方）・金額」。同じ日に同じ店・同じ金額が2件あれば2件として数える。"""
    from collections import Counter
    key = lambda date, shop, amt: (date, _search_norm(norm_shop(shop)), int(amt))
    page = [r for r in recs if pay_count(r) <= 1]
    page = [dict(r, amount=abs(r["amount"])) if r.get("adjust") and any(           # 金額調整あり：アプリにプラスで入っていればプラスで比べる
                x["card"] == card and x["date"] == r["date"] and x["amount"] == abs(r["amount"])
                and _same_shop(x.get("shop_raw") or x["shop"], r["shop_raw"]) for x in data.txns) else r for r in page]
    by_period = card == "aeon"                                       # イオン：ページは支払月をまたぐので、期間で突き合わせる
    if by_period and page:
        p_from, p_to = min(r["date"] for r in page), max(r["date"] for r in page)
        app = sorted([t for t in data.txns if t["card"] == card and t["amount"] != 0 and pay_count(t) <= 1 and p_from <= t["date"] <= p_to],
                     key=lambda t: t["date"], reverse=True)
    else:
        p_from = p_to = None
        app = statement_rows(data, card, pay_ym)["one"]
    # 日付・金額が同じで、店名が同じ（または片方が切れて短い）なら同じ明細。まず完全に同じ店名どうし、次に切れた店名どうしを組にする
    missing, extra = [], []
    left = list(app)
    unmatched = []
    for r in page:
        k = key(r["date"], r["shop_raw"], r["amount"])
        hit = next((t for t in left if key(t["date"], t.get("shop_raw") or t["shop"], t["amount"]) == k), None)
        if hit:
            left.remove(hit)
        else:
            unmatched.append(r)
    for r in unmatched:
        hit = next((t for t in left if t["date"] == r["date"] and t["amount"] == r["amount"]
                    and _same_shop(t.get("shop_raw") or t["shop"], r["shop_raw"])), None)
        if hit:
            left.remove(hit)
        else:
            missing.append({"date": r["date"], "shop": r["shop_raw"], "amount": r["amount"], "user": r.get("user", "")})
    for t in left:
        extra.append({"id": t["id"], "date": t["date"], "shop": t.get("shop_raw") or t["shop"], "amount": t["amount"],
                      "first_pay": t.get("first_pay") or "", "scan": str(t.get("file", "")).startswith("スキャン")})
    # 日付と金額が同じで、店名が少しだけ違う組は「店名の読み違いらしい組」としてまとめる
    suspects = []
    for m in list(missing):
        for e in list(extra):
            a, b = _search_norm(norm_shop(m["shop"])), _search_norm(norm_shop(e["shop"]))
            if m["date"] == e["date"] and m["amount"] == e["amount"] and (_dist1(a, b) or _dist_le(a, b, 2)):
                suspects.append({"date": m["date"], "amount": m["amount"], "page_shop": m["shop"], "app_shop": e["shop"], "id": e["id"]})
                missing.remove(m)
                extra.remove(e)
                break
    # アプリの中に、別の支払月として入っている明細（楽天だけ。イオンは期間で突き合わせるので要らない）
    for m in (missing if not by_period else []):
        k = key(m["date"], m["shop"], m["amount"])
        o = next((t for t in data.txns if t["card"] == card and pay_count(t) <= 1
                  and key(t["date"], t.get("shop_raw") or t["shop"], t["amount"]) == k and first_pay_ym(t) != pay_ym), None)
        if o:
            m["other_ym"] = first_pay_ym(o)
    # 分割払い：ページの「○回目」と、アプリのその支払月の回を突き合わせる（楽天のページ）
    app_inst = statement_rows(data, card, pay_ym)["inst"] if not by_period else []
    isig = lambda date, shop, n: (date, _search_norm(norm_shop(shop)), n)
    have = {isig(x["txn"]["date"], x["txn"].get("shop_raw") or x["txn"]["shop"], x["n"]): x for x in app_inst}
    inst_missing, inst_shift = [], []
    for r in recs:
        n = pay_count(r)
        if n <= 1 or by_period:
            continue
        k_page = r.get("k")                                          # ページの「○回目」
        if not k_page and r.get("first_pay"):
            y, m = int(r["first_pay"][:4]), int(r["first_pay"][5:7])
            k_page = (int(pay_ym[:4]) - y) * 12 + int(pay_ym[5:7]) - m + 1
        x = have.get(isig(r["date"], r["shop_raw"], n))
        if x is None:
            o = next((t for t in data.txns if t["card"] == card and pay_count(t) == n
                      and isig(t["date"], t.get("shop_raw") or t["shop"], n) == isig(r["date"], r["shop_raw"], n)), None)
            inst_missing.append({"date": r["date"], "shop": r["shop_raw"], "n": n, "k": k_page,
                                 "app_first": first_pay_ym(o) if o else None})
        elif k_page and x["k"] != k_page:
            inst_shift.append({"date": r["date"], "shop": r["shop_raw"], "n": n, "k_page": k_page, "k_app": x["k"]})
    S = statement_rows(data, card, pay_ym) if not by_period else None
    app_total = S["total"] if S else None
    return {"page_n": len(page), "page_sum": sum(r["amount"] for r in page), "app_n": len(app), "app_sum": sum(t["amount"] for t in app),
            "pay_total": pay_total, "app_total": app_total,                 # ページの「お支払い予定金額」と、一覧の合計
            "diff": app_total - pay_total if (pay_total is not None and app_total is not None) else None,
            "app_inst_sum": S["inst_sum"] if S else None,
            "page_refund": sum(r["amount"] for r in page if r["amount"] < 0),
            "missing": missing, "extra": extra, "suspects": suspects, "inst_missing": inst_missing, "inst_shift": inst_shift,
            "page_inst_n": 0 if by_period else sum(1 for r in recs if pay_count(r) > 1), "app_inst_n": len(app_inst),
            "by_period": by_period, "from": p_from, "to": p_to,
            "best_ym": _best_ym(page, card)}


def _best_ym(page, card):
    """ページの1回払いが、いちばん多く入る支払月（決まりどおりの支払月で数える）。"""
    from collections import Counter
    c = Counter(first_pay_ym(dict(r, card=card, first_pay=None)) for r in page)
    return c.most_common(1)[0][0] if c else None


def _dist_le(a, b, n):
    """2つの文字列の違いが n 文字以内か（短い店名どうしの読み違いを見つける目安）。"""
    if abs(len(a) - len(b)) > n:
        return False
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1] <= n and min(len(a), len(b)) >= 4


def _same_shop(a, b):
    """同じ店とみなすか：そろえた店名が同じか、片方がもう片方の頭の部分（4文字以上）と同じ（ページで店名が切れて出るため）。"""
    na, nb = _search_norm(norm_shop(a)), _search_norm(norm_shop(b))
    if na == nb:
        return True
    s, l = (na, nb) if len(na) <= len(nb) else (nb, na)
    return len(s) >= 4 and l.startswith(s)


def _first_from_k(pay_ym, k):
    """支払月 pay_ym が k回目なら、1回目の支払月はいつか。"""
    y, m = int(pay_ym[:4]), int(pay_ym[5:7]) - (int(k) - 1)
    while m < 1:
        m += 12
        y -= 1
    return "%d-%02d" % (y, m)


def delete_txn(data, txn_id):
    """明細を1件外す（照合で「アプリにあって、ページに無い」と分かったものなど）。メモ・手動の区分も一緒に外す。"""
    t = next((x for x in data.txns if x["id"] == txn_id), None)
    if t is None:
        raise ValueError("その明細が見つかりません。")
    data.txns.remove(t)
    data.memos.pop(txn_id, None)
    data.manual.pop(txn_id, None)
    if txn_id in data.settings.get("no_analysis", []):
        data.settings["no_analysis"].remove(txn_id)
    return t



def by_unit_targets(data, txns, ym):
    """勘定科目別の利用額を、設定タブの区分の順（共同枠はまとめて1つ）に並べ、その月の目標額と超過額を付ける。
       使った額か目標のある区分だけを出し、未分類はいちばん下。"""
    used = {g["cat"]: g for g in by_unit(data, txns)}
    out, seen = [], set()
    for c in display_order(data):
        g = group_of(data, c)
        key = g["name"] if g else c
        if key in seen:
            continue
        seen.add(key)
        e = used.get(key, {"cat": key, "n": 0, "sum": 0, "members": []})
        tg = cat_base(data, ym, key)
        if e["sum"] == 0 and tg == 0:
            continue
        out.append(dict(e, members=group_members(data, g) if g else [], target=tg,
                        over=max(0, e["sum"] - tg) if tg > 0 else 0, pct=round(e["sum"] / tg * 100) if tg > 0 else None))
    if UNCAT in used:
        out.append(dict(used[UNCAT], members=[], target=0, over=0, pct=None))
    return out


def set_flag(data, txn_id, on):
    """明細に「注目」の印を付ける・外す（明細タブ）。分割払いの行は、買ったときの明細に付く（どの月の行にも出る）。"""
    flags = data.settings.setdefault("flags", [])
    if on and txn_id not in flags:
        flags.append(txn_id)
    if not on and txn_id in flags:
        flags.remove(txn_id)
    return txn_id in flags


# ── 印刷（クレジット月間分析表） ─────────────────────────────
PRINT_FLAG_MAX = 8                                   # 注目の明細は、1枚に収めるため8件まで


def print_month_data(data, ym, today):
    """印刷タブの「クレジット月間分析表」の中身（数字はすべてここで計算する）。"""
    a, b = month_range(ym)
    P = month_plain(data, ym, today)
    bills = bills_for_month(data, ym)
    known = [c for c in CARDS if bills[c]["src"] in ("pdf", "history")]
    bill_total = sum(bills[c]["amount"] for c in known) if known else None
    units = []
    for u in analysis_units(data):
        blk = unit_block(data, ym, today, u)
        cmp = month_compare(data, ym, u["cats"])
        tg, act = blk["target"], blk["actual"]
        units.append({"name": u["key"], "target": tg, "actual": act, "remain": tg - act if tg > 0 else None,
                      "pct": round(act / tg * 100) if tg > 0 else None, "prev": cmp["prev"], "last_year": cmp["last_year"],
                      "over": tg > 0 and act > tg, "member_of": u.get("member_of")})
    rows = month_ledger(data, ym)
    flags = set(data.settings.get("flags", []))
    flagged = [{"date": t["date"], "shop": t.get("shop_raw") or t["shop"], "amount": t["amount"], "card": CARD_NAMES.get(t["card"], t["card"]),
                "memo": data.memos.get(t["id"], "")} for t in sorted(rows, key=lambda t: t["date"]) if t["id"] in flags]
    return {"ym": ym, "from": a, "to": b, "printed": today,
            "total": {"actual": P["actual"], "target": P["target"], "remain": P["remain"], "pct": round(P["pct"]),
                      "per_day": per_day_left(P["remain"], ym, today)},
            "bills": {c: {"amount": bills[c]["amount"] if c in known else None, "pay_date": bills[c]["pay_date"]} for c in CARDS},
            "card_names": dict(CARDS),
            "bill_total": bill_total, "budget": base_target(data, ym), "verdict": bill_verdict(bill_total, base_target(data, ym)),
            "units": units, "cats": by_unit_targets(data, rows, ym),
            "flagged": flagged[:PRINT_FLAG_MAX], "flagged_more": max(0, len(flagged) - PRINT_FLAG_MAX),
            "title": data.settings.get("month_notes", {}).get(ym, ""),
            "comment": data.settings.get("month_comments", {}).get(ym, "")}


def default_statement_ym(data, card, today):
    """取込タブの一覧で、はじめに出す支払月：1回払いの入っている、いちばん新しい支払月（今の締め前の月まで）。
       まだどの月にも無ければ、今の締め前の支払月。"""
    open_ym = open_pay_ym(card, today)
    yms = {first_pay_ym(t) for t in data.txns if t["card"] == card and pay_count(t) <= 1 and t["amount"] != 0}
    yms = [m for m in yms if m <= open_ym]
    return max(yms) if yms else open_ym


# ── データの遅れ（明細は6日ほど遅れて入る） ─────────────────────────
DATA_LAG_DAYS = 6


def lag_day(ym, today, lag=DATA_LAG_DAYS):
    """理想ラインの日：今月なら「今日の日 − 遅れの日数」（0より小さくしない）、締まった月はその月の日数、まだの月は0。"""
    a, b = month_range(ym)
    if today > b:
        return dim(ym)
    if today < a:
        return 0
    return max(0, int(today[8:10]) - lag)


NEW_BATCHES = 2                                     # NEW を出す取り込みの回数（今回と前回）


def is_new(data, t):
    """今回か前回の取り込み（確定）で新しく増えた明細（利用日ではない）。取り込み直しで置き換えた明細は、最初の日時のままなので入らない。"""
    return t.get("card") != CASH and bool(t.get("imported_at")) and t["imported_at"] in data.settings.get("new_batches", [])   # 手入力の現金は NEW にしない


# ── 現金の手入力（現金タブ） ─────────────────────────────────
def _cash_txn(data, cid, date, shop, amount, at=None):
    return {"id": cid, "card": CASH, "date": date, "shop": norm_shop(shop), "shop_raw": shop, "amount": int(amount),
            "user": "", "pay": "現金", "file": "現金の手入力", "imported_at": at or now_str()}


def _check_cash(date, shop, amount):
    try:
        to_date(date)
    except Exception:
        raise ValueError("利用日が読めません（2026-11-14 のように入れてください）。")
    if not str(shop or "").strip():
        raise ValueError("店名を入れてください。")
    try:
        a = int(str(amount).replace(",", "").replace("¥", "").replace("円", "").strip())
    except ValueError:
        raise ValueError("金額は数字で入れてください。")
    if a == 0:
        raise ValueError("金額を入れてください。")
    return a


def add_cash(data, date, shop, cat, amount, include=True, memo="", flag=False, at=None):
    """現金を1件入れる。include=True なら分析に加える（data.txns）、False なら現金タブだけ（cash_hidden）。戻り値: id"""
    amount = _check_cash(date, shop, amount)
    cid = "c%d" % data.seq
    data.seq += 1
    shop = str(shop).strip()
    if include:
        data.txns.append(_cash_txn(data, cid, date, shop, amount, at))
        if cat:
            data.manual[cid] = cat
        if memo:
            data.memos[cid] = memo
    else:
        data.settings.setdefault("cash_hidden", []).append(
            {"id": cid, "date": date, "shop": shop, "amount": amount, "cat": cat or UNCAT, "memo": memo or "", "at": at or now_str()})
    if flag:
        set_flag(data, cid, True)
    return cid


def _find_cash(data, cid):
    t = next((x for x in data.txns if x["id"] == cid and x["card"] == CASH), None)
    if t:
        return "in", t
    h = next((x for x in data.settings.get("cash_hidden", []) if x["id"] == cid), None)
    if h:
        return "out", h
    raise ValueError("その現金の明細が見つかりません。")


def cash_row(data, cid):
    where, x = _find_cash(data, cid)
    if where == "in":
        return {"id": cid, "date": x["date"], "shop": x["shop_raw"], "amount": x["amount"], "cat": classify(data, x)["cat"],
                "memo": data.memos.get(cid, ""), "include": True, "flag": cid in data.settings.get("flags", [])}
    return {"id": cid, "date": x["date"], "shop": x["shop"], "amount": x["amount"], "cat": x.get("cat") or UNCAT,
            "memo": x.get("memo", ""), "include": False, "flag": cid in data.settings.get("flags", [])}


def update_cash(data, cid, **f):
    """現金の明細を直す。f: date・shop・amount・cat・memo・include・flag（渡したものだけ）。「加える／加えない」も切り替えられる。"""
    r = cash_row(data, cid)
    r.update({k: v for k, v in f.items() if v is not None and k in ("date", "shop", "amount", "cat", "memo", "include")})
    r["amount"] = _check_cash(r["date"], r["shop"], r["amount"])
    where, x = _find_cash(data, cid)
    at = x.get("imported_at") if where == "in" else x.get("at")
    # いったん外して、入れ直す（同じ id のまま）
    if where == "in":
        data.txns.remove(x)
    else:
        data.settings["cash_hidden"].remove(x)
    data.manual.pop(cid, None)
    data.memos.pop(cid, None)
    if r["include"]:
        data.txns.append(_cash_txn(data, cid, r["date"], str(r["shop"]).strip(), r["amount"], at))
        if r["cat"] and r["cat"] != UNCAT:
            data.manual[cid] = r["cat"]
        if r["memo"]:
            data.memos[cid] = r["memo"]
    else:
        data.settings.setdefault("cash_hidden", []).append({"id": cid, "date": r["date"], "shop": str(r["shop"]).strip(), "amount": r["amount"],
                                                           "cat": r["cat"] or UNCAT, "memo": r["memo"] or "", "at": at or now_str()})
    if f.get("flag") is not None:
        set_flag(data, cid, bool(f["flag"]))
    return cash_row(data, cid)


def delete_cash(data, cid):
    where, x = _find_cash(data, cid)
    if where == "in":
        data.txns.remove(x)
    else:
        data.settings["cash_hidden"].remove(x)
    data.manual.pop(cid, None)
    data.memos.pop(cid, None)
    set_flag(data, cid, False)
    return x


def cash_list(data, ym):
    """その月の現金（分析に加えるもの・加えないもの）。利用日の新しい順。"""
    a, b = month_range(ym)
    ids = [x["id"] for x in data.txns if x["card"] == CASH and a <= x["date"] <= b] + \
          [x["id"] for x in data.settings.get("cash_hidden", []) if a <= x["date"] <= b]
    rows = sorted((cash_row(data, i) for i in ids), key=lambda r: (r["date"], r["id"]), reverse=True)
    return {"rows": rows, "n": len(rows), "sum": sum(r["amount"] for r in rows),
            "in_sum": sum(r["amount"] for r in rows if r["include"]), "out_sum": sum(r["amount"] for r in rows if not r["include"])}


# ── 分析に加えるか（カードの明細・現金） ─────────────────────────
def in_analysis(data, txn_id):
    """その明細が分析に加わっているか（カードは no_analysis に無ければ加える、現金は cash_hidden に無ければ加える）。"""
    if txn_id in data.settings.get("no_analysis", []):
        return False
    return not any(x["id"] == txn_id for x in data.settings.get("cash_hidden", []))


def set_in_analysis(data, txn_id, on):
    """分析に加える／加えないを切り替える。現金は現金タブと同じ動き（update_cash）。戻り値: 加わっているか"""
    on = bool(on)
    if any(x["id"] == txn_id for x in data.txns if x["card"] == CASH) or \
            any(x["id"] == txn_id for x in data.settings.get("cash_hidden", [])):
        return update_cash(data, txn_id, include=on)["include"]
    if not any(x["id"] == txn_id for x in data.txns):
        raise ValueError("その明細が見つかりません。")
    lst = data.settings.setdefault("no_analysis", [])
    if on and txn_id in lst:
        lst.remove(txn_id)
    if not on and txn_id not in lst:
        lst.append(txn_id)
    return txn_id not in lst


def analysis_data(data, include_all=False):
    """分析（明細・カレンダー・月間・年間・過去比較・AI・印刷）で使うデータ。もとの data は変えない（設定などは共有）。
       ふだん：「分析に加えない」カードの明細を外す。include_all=True：加えない明細と、現金タブだけの現金も入れる（全部の支払い）。"""
    if not include_all:
        ex = set(data.settings.get("no_analysis", []))
        if not ex:
            return data
        v = copy.copy(data)                                   # 浅いコピー（_today などの持ち物もそのまま）
        v.txns = [t for t in data.txns if t["id"] not in ex]
        return v
    hidden = data.settings.get("cash_hidden", [])
    if not hidden:
        return data
    manual, memos = dict(data.manual), dict(data.memos)
    extra = []
    for h in hidden:
        extra.append(_cash_txn(data, h["id"], h["date"], h["shop"], h["amount"], h.get("at")))
        if h.get("cat") and h["cat"] != UNCAT:
            manual[h["id"]] = h["cat"]
        if h.get("memo"):
            memos[h["id"]] = h["memo"]
    v = copy.copy(data)
    v.txns, v.manual, v.memos = data.txns + extra, manual, memos
    return v


def excluded_count(data, ym):
    """その月の「分析に加えない」明細の件数と金額（カード・現金）。"""
    a, b = month_range(ym)
    ex = set(data.settings.get("no_analysis", []))
    rows = [t for t in ledger(data) if t["id"] in ex and a <= t["date"] <= b] + \
           [x for x in data.settings.get("cash_hidden", []) if a <= x["date"] <= b]
    return {"n": len(rows), "sum": sum(x["amount"] for x in rows)}


# ── 食費を 食品購入費・外食 に分ける（2026-11-29） ─────────────────────
FOOD_GROUP, FOOD_BUY, FOOD_OUT, FOOD_BUY_RATIO, FOOD_OUT_RATIO = "食費", "食品購入費", "外食", 32, 5   # 食費37％ → 32％＋5％


def split_food(data):
    """今までの食費はすべて食品購入費に。外食を加え、2つを合算枠「食費」にまとめる（分析は食費で合算して見る）。"""
    s = data.settings
    cats = s["categories"]
    if FOOD_GROUP not in cats or FOOD_BUY in cats or find_group(data, FOOD_GROUP):
        return False
    ratio = s.get("cat_ratio", {}).get(FOOD_GROUP)
    months = {ym: m.get(FOOD_GROUP) for ym, m in s.get("cat_targets", {}).items() if FOOD_GROUP in m}
    rename_category(data, FOOD_GROUP, FOOD_BUY)           # ルール・手動の区分・メモはそのまま食品購入費へ
    for ym, v in months.items():                          # 月ごとに入れた食費の目標は、食費（合算枠）に残す
        s["cat_targets"][ym].pop(FOOD_BUY, None)
        s["cat_targets"][ym][FOOD_GROUP] = v
    cats = s["categories"]
    cats.insert(cats.index(FOOD_BUY) + 1, FOOD_OUT)
    ac = s.get("analysis_cats", [])
    if FOOD_BUY in ac and FOOD_OUT not in ac:
        ac.insert(ac.index(FOOD_BUY) + 1, FOOD_OUT)
    total = s["default_target"]
    if ratio is not None:                                 # 比率：食品購入費 32％、外食 5％（食費 37％を分ける）
        s["cat_ratio"][FOOD_BUY] = FOOD_BUY_RATIO
        s["cat_ratio"][FOOD_OUT] = FOOD_OUT_RATIO
        s.setdefault("cat_note", {})[FOOD_BUY] = "{:,}円×{}%".format(total, s["cat_ratio"][FOOD_BUY])
        s["cat_note"][FOOD_OUT] = "{:,}円×{}%".format(total, FOOD_OUT_RATIO)
    else:
        s["cat_default"].setdefault(FOOD_OUT, 0)
    s.setdefault("budget_groups", []).insert(0, {"name": FOOD_GROUP, "sum": True, "members": [FOOD_BUY, FOOD_OUT],
                                                 "note": "食品購入費＋外食（分析は食費で合算）"})
    recalc_ratio_targets(data)
    return True
