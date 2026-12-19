package in.saurabh.counter;
import android.app.*;
import android.os.*;
import android.content.*;
import android.graphics.*;
import android.graphics.drawable.*;
import android.speech.RecognizerIntent;
import android.widget.*;
import android.view.*;
import android.text.InputType;
import android.provider.Settings;
import java.util.*;
import java.util.regex.*;
import org.json.*;
public class Main extends Activity {
 LinearLayout box;SharedPreferences p; EditText note,amt,qty; Spinner cat,method,kind,lang;TextView stats,greeting,status; Handler handler=new Handler(Looper.getMainLooper()); boolean syncing,active,homeVisible; Button saveButton; Runnable refresh=new Runnable(){public void run(){if(!active)return;updateGreeting();if(homeVisible)sync();handler.postDelayed(this,30000);}};
 String id;boolean busy;
 String[] cats={"Stationery","Printing","Photocopy","Passport Photos","Spiral Binding","Lamination","Toys","Gifts","BSES Bill Payment","Other"};
 int navy=0xff10274b,blue=0xff205fd9,green=0xff08795b;
 int dp(int x){return Math.round(x*getResources().getDisplayMetrics().density);}
 void panel(){ScrollView scroll=new ScrollView(this);box=new LinearLayout(this);box.setOrientation(LinearLayout.VERTICAL);box.setPadding(dp(20),dp(22),dp(20),dp(30));scroll.setFillViewport(true);if(Build.VERSION.SDK_INT>=35){scroll.setOnApplyWindowInsetsListener((v,insets)->{android.graphics.Insets bars=insets.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());v.setPadding(bars.left,bars.top,bars.right,bars.bottom);return insets;});}scroll.addView(box);scroll.setBackgroundColor(0xfff3f7ff);setContentView(scroll);homeVisible=false;}
 <T extends View>T add(T v){LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.bottomMargin=dp(10);box.addView(v,lp);return v;}
 TextView label(String s,int size){TextView t=add(new TextView(this));t.setText(s);t.setTextSize(size);t.setTextColor(navy);if(size>18)t.setTypeface(Typeface.DEFAULT_BOLD);return t;}
 Button button(String text,int color,Runnable action){Button b=add(new Button(this));b.setAllCaps(false);b.setText(text);b.setTextColor(Color.WHITE);b.setTextSize(18);b.setMinHeight(dp(54));GradientDrawable g=new GradientDrawable();g.setColor(color);g.setCornerRadius(dp(13));b.setBackground(g);b.setOnClickListener(v->action.run());return b;}
 EditText edit(String hint,String value){EditText e=add(new EditText(this));e.setText(value);e.setHint(hint);e.setTextSize(18);e.setTextColor(navy);return e;}
 Spinner choose(String... a){Spinner s=add(new Spinner(this));s.setMinimumHeight(dp(48));s.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,a));return s;}
 void info(String s){Toast.makeText(this,s,Toast.LENGTH_LONG).show();}
 void error(Exception e){runOnUiThread(()->{busy=false;if(saveButton!=null)saveButton.setEnabled(true);info("Check Wi-Fi and PC. "+e.getMessage());});}
 public void onCreate(Bundle b){super.onCreate(b);p=Payments.pref(this);getWindow().setStatusBarColor(navy);getWindow().setNavigationBarColor(0xfff3f7ff);home();}
 void pair(){
  panel();button("‹  Back",navy,this::home);label("Connect to the shop PC",21);label("Use Settings → Pair phone on the computer. Enter the address, 16-character fingerprint and code shown there.",16);
  EditText host=edit("PC address",p.getString("host","")),pin=edit("Fingerprint",p.getString("pin","")),code=edit("Pairing code","");
  button("Connect",blue,()->{
   if(busy)return;busy=true;
   String newHost=host.getText().toString().trim(),newPin=pin.getText().toString().trim().toLowerCase(Locale.ROOT);
   String key=code.getText().toString().trim();
   new Thread(()->{try{JSONObject j=Payments.postAt(this,"connect",new JSONObject().put("code",key),newHost,newPin);synchronized(Payments.class){SharedPreferences.Editor e=p.edit();if(!newPin.equals(p.getString("pin","")))for(String k:p.getAll().keySet())if(k.startsWith("pending-"))e.remove(k);e.putString("host",newHost).putString("pin",newPin).putString("token",j.getString("token")).apply();}runOnUiThread(()->{busy=false;home();});}catch(Exception e){error(e);}}).start();
  });
 }
 GradientDrawable shape(int color,int radius){GradientDrawable g=new GradientDrawable();g.setColor(color);g.setCornerRadius(dp(radius));return g;}
 TextView in(LinearLayout parent,String text,int size,int color,boolean bold){TextView t=new TextView(this);t.setText(text);t.setTextSize(size);t.setTextColor(color);if(bold)t.setTypeface(Typeface.DEFAULT_BOLD);parent.addView(t,new LinearLayout.LayoutParams(-1,-2));return t;}
 void space(int height){View v=new View(this);box.addView(v,new LinearLayout.LayoutParams(1,dp(height)));}
 void updateGreeting(){if(greeting==null||!homeVisible)return;int h=Calendar.getInstance().get(Calendar.HOUR_OF_DAY);greeting.setText("Good "+(h<12?"morning":h<17?"afternoon":"evening")+",\nPurushottam");}
 @Override protected void onResume(){super.onResume();active=true;handler.removeCallbacks(refresh);handler.post(refresh);}
 @Override protected void onPause(){active=false;handler.removeCallbacks(refresh);super.onPause();}
 void home(){
  if(busy)return;
  panel();homeVisible=true;
  LinearLayout header=add(new LinearLayout(this));header.setGravity(Gravity.CENTER_VERTICAL);
  ImageView logo=new ImageView(this);int icon=getResources().getIdentifier("shop","drawable",getPackageName());if(icon!=0)logo.setImageResource(icon);
  header.addView(logo,new LinearLayout.LayoutParams(dp(44),dp(44)));
  TextView brand=new TextView(this);brand.setText("MEENA\nSaurabh Stationery");brand.setTextColor(navy);brand.setTextSize(15);brand.setTypeface(Typeface.DEFAULT_BOLD);brand.setPadding(dp(10),0,0,0);header.addView(brand,new LinearLayout.LayoutParams(0,-2,1));
  Button settings=new Button(this);settings.setText("⚙");settings.setTextSize(23);settings.setContentDescription("Settings");settings.setAllCaps(false);settings.setTextColor(navy);settings.setBackground(shape(Color.WHITE,18));header.addView(settings,new LinearLayout.LayoutParams(dp(50),dp(50)));settings.setOnClickListener(v->settings());
  space(18);greeting=label("",29);updateGreeting();label("Ready to record a sale or expense?",17);
  space(20);
  LinearLayout hero=add(new LinearLayout(this));hero.setOrientation(LinearLayout.VERTICAL);hero.setGravity(Gravity.CENTER);hero.setPadding(dp(12),dp(18),dp(12),dp(22));hero.setBackground(shape(Color.WHITE,24));
  View mic=new View(this){Paint paint=new Paint(3);@Override protected void onDraw(Canvas c){super.onDraw(c);float d=Math.min(getWidth(),getHeight()),x=getWidth()/2f,y=getHeight()/2f;c.save();c.translate(x,y);c.scale(d/180f,d/180f);paint.setStyle(Paint.Style.FILL);paint.setColor(0xffe0ebff);c.drawCircle(0,0,89,paint);paint.setColor(blue);c.drawCircle(0,0,74,paint);paint.setColor(Color.WHITE);c.drawRoundRect(-12,-38,12,11,12,12,paint);paint.setStyle(Paint.Style.STROKE);paint.setStrokeWidth(5);paint.setStrokeCap(Paint.Cap.ROUND);c.drawArc(-25,-15,25,27,0,180,false,paint);c.drawLine(0,27,0,40,paint);c.drawLine(-13,40,13,40,paint);c.restore();}};
  mic.setContentDescription("Speak to MEENA");mic.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_YES);mic.setFocusable(true);mic.setClickable(true);mic.setOnClickListener(v->speak());hero.addView(mic,new LinearLayout.LayoutParams(dp(180),dp(180)));
  TextView title=in(hero,"Speak to MEENA",24,navy,true);title.setGravity(Gravity.CENTER);title.setPadding(0,dp(9),0,0);title.setOnClickListener(v->speak());
  TextView tip=in(hero,"Tap the microphone and say your entry",15,0xff475775,false);tip.setGravity(Gravity.CENTER);tip.setPadding(0,dp(7),0,0);
  button("＋  Add your entry",navy,()->review(""));
  space(8);LinearLayout card=add(new LinearLayout(this));card.setOrientation(LinearLayout.VERTICAL);card.setPadding(dp(16),dp(15),dp(16),dp(15));card.setBackground(shape(Color.WHITE,18));
  in(card,"TODAY'S SALES",13,0xff475775,true);stats=in(card,"—",26,navy,true);
  status=in(card,p.contains("token")?"Connecting to shop PC…":"Not connected to shop PC",15,0xff475775,false);status.setPadding(0,dp(7),0,0);
  if(!p.contains("token"))button("Connect to shop PC",green,this::pair);
  sync();
 }
 void review(String transcript){
  panel();id=UUID.randomUUID().toString();button("‹  Home",navy,this::home);
  label("Review your entry",26);label("Check the details before saving.",16);
  label("Item or transcript",16);note=edit("e.g. Sold 2 pens for ₹40",transcript);
  button("Read typed entry",blue,()->parse(note.getText().toString()));
  label("Entry type",16);kind=choose("Sale","Expense");label("Category",16);cat=choose(cats);cat.setSelection(cats.length-1);label("Payment",16);method=choose("Cash","UPI");
  label("Quantity",16);qty=edit("Quantity","1");qty.setInputType(InputType.TYPE_CLASS_NUMBER);
  label("Total amount (₹)",16);amt=edit("Total amount","");amt.setInputType(InputType.TYPE_CLASS_NUMBER|InputType.TYPE_NUMBER_FLAG_DECIMAL);
  saveButton=button("Save to shop ledger",green,this::save);
  if(!p.contains("token"))label("Connect to the shop PC from Home before saving. No entry is saved while disconnected.",16);
  if(!transcript.isEmpty())parse(transcript);
 }
 void settings(){
  if(busy)return;panel();button("‹  Home",navy,this::home);label("Settings",26);
  label("Speech language",18);lang=choose("English • India","Hindi / Hinglish");lang.setSelection(p.getInt("lang",0));lang.setOnItemSelectedListener(new android.widget.AdapterView.OnItemSelectedListener(){public void onItemSelected(AdapterView<?> parent,View v,int position,long row){p.edit().putInt("lang",position).apply();}public void onNothingSelected(AdapterView<?> parent){}});
  label("Shop connection",18);label(p.contains("token")?"Paired with "+p.getString("host",""):"Your phone is not paired yet.",16);button("Connect / pair again",blue,this::pair);
  label("Payment alerts (optional)",18);label("MEENA can read supported Paytm for Business and Google Pay for Business payment notifications. Android grants broad notification access; only matched receipts are sent to your paired shop PC for review. Sync runs automatically while the app is open.",16);
  Switch enabled=add(new Switch(this));enabled.setText("Payment alerts");enabled.setTextSize(18);enabled.setChecked(p.getBoolean("enabled",false));enabled.setOnCheckedChangeListener((v,on)->{
   p.edit().putBoolean("enabled",on).apply();
   if(on)startActivity(new Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS));
   else for(String k:p.getAll().keySet())if(k.startsWith("pending-"))p.edit().remove(k).apply();
  });
  button("Manage notification access",navy,()->startActivity(new Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS)));
 }
 void sync(){
  if(syncing||!homeVisible||!p.contains("token"))return;syncing=true;
  final TextView target=stats,connection=status;
  new Thread(()->{try{
   boolean alertsOk=true;try{Payments.flush(this);}catch(Exception e){alertsOk=false;}
   JSONObject j=Payments.post(this,"state",new JSONObject());JSONArray a=j.getJSONArray("items");long total=0;for(int i=0;i<a.length();i++){JSONObject x=a.getJSONObject(i);if("Sale".equals(x.getString("kind")))total+=x.getLong("amount");}
   final String msg=String.format(Locale.ENGLISH,"₹%,.2f",total/100.0);final int alerts=j.getJSONArray("alerts").length();final boolean ok=alertsOk;
   runOnUiThread(()->{syncing=false;if(!homeVisible||stats!=target){if(homeVisible)sync();return;}target.setText(msg);connection.setText(ok?"● Connected to shop PC"+(alerts>0?"  ·  "+alerts+" alerts to review":""):"● Connected · payment alerts will retry");connection.setTextColor(green);});
  }catch(Exception e){runOnUiThread(()->{syncing=false;if(homeVisible&&stats==target){target.setText("—");connection.setText("Shop PC unavailable · reconnect to shop Wi-Fi");connection.setTextColor(0xffa1531a);}});}}).start();
 }
 @Override public void onBackPressed(){if(busy)return;if(!homeVisible)home();else super.onBackPressed();}
 void speak(){
  if(!p.getBoolean("speechConsent",false)){new AlertDialog.Builder(this).setTitle("Voice entry").setMessage("Your phone’s speech recognition service may process your voice online. You can always type an entry instead.").setNegativeButton("Type instead",(d,w)->review("")).setPositiveButton("Continue",(d,w)->{p.edit().putBoolean("speechConsent",true).apply();speak();}).show();return;}
  int l=p.getInt("lang",0);
  Intent i=new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,RecognizerIntent.LANGUAGE_MODEL_FREE_FORM).putExtra(RecognizerIntent.EXTRA_LANGUAGE,l==0?"en-IN":"hi-IN").putExtra(RecognizerIntent.EXTRA_PROMPT,"MEENA · Say item, total and payment");
  try{startActivityForResult(i,3);}catch(Exception e){info("Speech unavailable. Type the sale.");}
 }
 protected void onActivityResult(int r,int result,Intent data){super.onActivityResult(r,result,data);if(r==3&&result==RESULT_OK&&data!=null){ArrayList<String> a=data.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS);if(a!=null&&!a.isEmpty()){review(a.get(0));}}}
 void parse(String raw){
  String s=raw.toLowerCase(Locale.ROOT).replace(",","");StringBuilder digits=new StringBuilder();for(char c:s.toCharArray())digits.append(Character.isDigit(c)?(char)('0'+Character.digit(c,10)):c);
  Matcher m=Pattern.compile("[0-9]+(?:\\.[0-9]+)?").matcher(digits);ArrayList<String> nums=new ArrayList<>();while(m.find())nums.add(m.group());
  if(nums.size()==0){info("Enter the total in digits.");amt.setText("");return;}
  amt.setText(nums.get(nums.size()-1));qty.setText(nums.size()>1?nums.get(0):"1");
  method.setSelection(s.matches(".*(upi|paytm|google pay|online|यूपीआई|पेटीएम|ऑनलाइन).*")?1:0);kind.setSelection(s.matches(".*(expense|kharch|खर्च).*")?1:0);
  String[] patterns={"stationery|pen|copybook|notebook|पेन|कॉपी","print|प्रिंट","photocopy|xerox|फोटोकॉपी","passport|पासपोर्ट","bind|बाइंड","lamina|लेमिन","toy|khilaun|खिलौन","gift|गिफ्ट","bses|electricity|bijli|बिजली"};
  cat.setSelection(cats.length-1);for(int i=0;i<patterns.length;i++)if(s.matches(".*("+patterns[i]+").*")){cat.setSelection(i);break;}
  info("Check the suggested amount, category and quantity.");
 }
 void save(){
  if(busy)return;
  if(!p.contains("token")){info("Connect to your shop PC first.");return;}
  try{
   JSONObject d=new JSONObject().put("id",id).put("kind",kind.getSelectedItem()).put("category",cat.getSelectedItem()).put("method",method.getSelectedItem()).put("amount",amt.getText().toString()).put("qty",Integer.parseInt(qty.getText().toString())).put("description",note.getText().toString());
   if(!(Double.parseDouble(d.getString("amount"))>0)||d.getInt("qty")<1)throw new Exception();
   busy=true;saveButton.setEnabled(false);new Thread(()->{try{Payments.post(this,"entry",d);runOnUiThread(()->{busy=false;info("Entry saved to shop ledger");home();});}catch(Exception e){error(e);}}).start();
  }catch(Exception e){info("Check amount and quantity.");}
 }
}