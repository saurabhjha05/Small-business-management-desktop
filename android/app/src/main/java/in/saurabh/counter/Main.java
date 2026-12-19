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
 LinearLayout box;SharedPreferences p; EditText note,amt,qty; Spinner cat,method,kind,lang;TextView stats;
 String id;boolean busy;
 String[] cats={"Stationery","Printing","Photocopy","Passport Photos","Spiral Binding","Lamination","Toys","Gifts","Other"};
 int navy=0xff10274b,blue=0xff205fd9,green=0xff08795b;
 int dp(int x){return Math.round(x*getResources().getDisplayMetrics().density);}
 void panel(){ScrollView scroll=new ScrollView(this);box=new LinearLayout(this);box.setOrientation(LinearLayout.VERTICAL);box.setPadding(dp(20),dp(44),dp(20),dp(46));scroll.addView(box);scroll.setBackgroundColor(0xfff3f7ff);setContentView(scroll);label("Saurabh Stationery",26);}
 <T extends View>T add(T v){LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.bottomMargin=dp(10);box.addView(v,lp);return v;}
 TextView label(String s,int size){TextView t=add(new TextView(this));t.setText(s);t.setTextSize(size);t.setTextColor(navy);if(size>18)t.setTypeface(Typeface.DEFAULT_BOLD);return t;}
 Button button(String text,int color,Runnable action){Button b=add(new Button(this));b.setAllCaps(false);b.setText(text);b.setTextColor(Color.WHITE);b.setTextSize(18);b.setMinHeight(dp(54));GradientDrawable g=new GradientDrawable();g.setColor(color);g.setCornerRadius(dp(13));b.setBackground(g);b.setOnClickListener(v->action.run());return b;}
 EditText edit(String hint,String value){EditText e=add(new EditText(this));e.setText(value);e.setHint(hint);e.setTextSize(18);e.setTextColor(navy);return e;}
 Spinner choose(String... a){Spinner s=add(new Spinner(this));s.setMinimumHeight(dp(48));s.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,a));return s;}
 void info(String s){Toast.makeText(this,s,Toast.LENGTH_LONG).show();}
 void error(Exception e){runOnUiThread(()->{busy=false;info("Check Wi-Fi and PC. "+e.getMessage());});}
 public void onCreate(Bundle b){super.onCreate(b);p=Payments.pref(this);if(p.contains("token"))home();else pair();}
 void pair(){
  panel();label("Connect to the shop PC",21);label("Use Settings → Pair phone on the computer. Enter the address, 16-character fingerprint and code shown there.",16);
  EditText host=edit("PC address",p.getString("host","")),pin=edit("Fingerprint",p.getString("pin","")),code=edit("Pairing code","");
  button("Connect",blue,()->{
   if(busy)return;busy=true;
   p.edit().remove("token").putString("host",host.getText().toString().trim()).putString("pin",pin.getText().toString().trim().toLowerCase(Locale.ROOT)).apply();
   String key=code.getText().toString().trim();
   new Thread(()->{try{JSONObject j=Payments.post(this,"connect",new JSONObject().put("code",key));p.edit().putString("token",j.getString("token")).apply();runOnUiThread(()->{busy=false;home();});}catch(Exception e){error(e);}}).start();
  });
 }
 void home(){
  panel();stats=label("Checking today’s sales…",19);id=UUID.randomUUID().toString();
  button("🎙   Speak to MEENA",blue,this::speak);lang=choose("English • India","Hindi / Hinglish");lang.setSelection(p.getInt("lang",0));
  note=edit("Item or transcript","");button("Read typed entry",navy,()->parse(note.getText().toString()));
  label("Check before saving",20);kind=choose("Sale","Expense");cat=choose(cats);method=choose("Cash","UPI");
  label("Quantity",15);qty=edit("Quantity","1");qty.setInputType(InputType.TYPE_CLASS_NUMBER);
  amt=edit("Total amount in ₹","");amt.setInputType(InputType.TYPE_CLASS_NUMBER|InputType.TYPE_NUMBER_FLAG_DECIMAL);
  button("Save to shop ledger",green,this::save);
  button("Refresh & retry alerts",navy,this::sync);
  label("Optional payment review",20);label("Android notification access is broad. MEENA filters Paytm for Business and Google Pay for Business receipts only. Amount, time, provider and a hashed ID go to the paired PC. Verify alerts on the PC.",15);
  Switch enabled=add(new Switch(this));enabled.setText("Payment alerts");enabled.setChecked(p.getBoolean("enabled",false));enabled.setOnCheckedChangeListener((v,on)->{
   p.edit().putBoolean("enabled",on).apply();
   if(on)startActivity(new Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS));
   else for(String k:p.getAll().keySet())if(k.startsWith("pending-"))p.edit().remove(k).apply();
  });
  button("Notification access",navy,()->startActivity(new Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS)));
  button("Pair again",navy,this::pair);sync();
 }
 void sync(){new Thread(()->{try{Payments.flush(this);JSONObject j=Payments.post(this,"state",new JSONObject());JSONArray a=j.getJSONArray("items");long total=0;for(int i=0;i<a.length();i++){JSONObject x=a.getJSONObject(i);if("Sale".equals(x.getString("kind")))total+=x.getLong("amount");}
 final String msg=String.format(Locale.ENGLISH,"Today  ₹%.2f   •   %d alerts",total/100.0,j.getJSONArray("alerts").length());runOnUiThread(()->stats.setText(msg));
 }catch(Exception e){runOnUiThread(()->stats.setText("PC unavailable · check Wi-Fi or pair again"));}}).start();}
 void speak(){
  int l=lang.getSelectedItemPosition();p.edit().putInt("lang",l).apply();
  Intent i=new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,RecognizerIntent.LANGUAGE_MODEL_FREE_FORM).putExtra(RecognizerIntent.EXTRA_LANGUAGE,l==0?"en-IN":"hi-IN").putExtra(RecognizerIntent.EXTRA_PROMPT,"MEENA · Say item, total and payment");
  try{startActivityForResult(i,3);}catch(Exception e){info("Speech unavailable. Type the sale.");}
 }
 protected void onActivityResult(int r,int result,Intent data){super.onActivityResult(r,result,data);if(r==3&&result==RESULT_OK&&data!=null){ArrayList<String> a=data.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS);if(a!=null&&!a.isEmpty()){note.setText(a.get(0));parse(a.get(0));}}}
 void parse(String raw){
  String s=raw.toLowerCase(Locale.ROOT).replace(",","");StringBuilder digits=new StringBuilder();for(char c:s.toCharArray())digits.append(Character.isDigit(c)?(char)('0'+Character.digit(c,10)):c);
  Matcher m=Pattern.compile("[0-9]+(?:\\.[0-9]+)?").matcher(digits);ArrayList<String> nums=new ArrayList<>();while(m.find())nums.add(m.group());
  if(nums.size()==0){info("Enter the total in digits.");amt.setText("");return;}
  amt.setText(nums.get(nums.size()-1));qty.setText(nums.size()>1?nums.get(0):"1");
  method.setSelection(s.matches(".*(upi|paytm|google pay|online|यूपीआई|पेटीएम|ऑनलाइन).*")?1:0);kind.setSelection(s.matches(".*(expense|kharch|खर्च).*")?1:0);
  String[] patterns={"stationery|pen|copybook|notebook|पेन|कॉपी","print|प्रिंट","photocopy|xerox|फोटोकॉपी","passport|पासपोर्ट","bind|बाइंड","lamina|लेमिन","toy|khilaun|खिलौन","gift|गिफ्ट"};
  cat.setSelection(8);for(int i=0;i<patterns.length;i++)if(s.matches(".*("+patterns[i]+").*")){cat.setSelection(i);break;}
  info("Check the suggested amount, category and quantity.");
 }
 void save(){
  if(busy)return;
  try{
   JSONObject d=new JSONObject().put("id",id).put("kind",kind.getSelectedItem()).put("category",cat.getSelectedItem()).put("method",method.getSelectedItem()).put("amount",amt.getText().toString()).put("qty",Integer.parseInt(qty.getText().toString())).put("description",note.getText().toString());
   if(!(Double.parseDouble(d.getString("amount"))>0))throw new Exception();
   busy=true;new Thread(()->{try{Payments.post(this,"entry",d);runOnUiThread(()->{busy=false;info("Recorded");home();});}catch(Exception e){error(e);}}).start();
  }catch(Exception e){info("Check amount and quantity.");}
 }
}