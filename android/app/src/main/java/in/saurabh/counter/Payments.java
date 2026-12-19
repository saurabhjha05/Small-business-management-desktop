package in.saurabh.counter;
import android.app.*;
import android.content.*;
import android.net.*;
import android.service.notification.*;
import java.util.*;
import java.util.regex.*;
import java.io.*;
import java.net.*;
import javax.net.ssl.*;
import java.security.*;
import java.security.cert.X509Certificate;
import org.json.*;
public class Payments extends NotificationListenerService {
 static SharedPreferences pref(Context c){return c.getSharedPreferences("stationery",0);}
 static String hex(byte[] b)throws Exception{StringBuilder s=new StringBuilder();for(byte x:MessageDigest.getInstance("SHA-256").digest(b))s.append(String.format("%02x",x&255));return s.toString();}
 static JSONObject post(Context context,String op,JSONObject body)throws Exception {
  SharedPreferences p=pref(context);
  return postAt(context,op,body,p.getString("host",""),p.getString("pin",""));
 }
 static JSONObject postAt(Context context,String op,JSONObject body,String host,String pin)throws Exception {
  SharedPreferences p=pref(context);
  if(!host.matches("(192\\.168|10\\.\\d{1,3}|172\\.(1[6-9]|2\\d|3[01]))\\.\\d{1,3}\\.\\d{1,3}")||!pin.matches("[a-f0-9]{16}"))throw new IOException("Check PC address and 16-character fingerprint.");
  ConnectivityManager cm=context.getSystemService(ConnectivityManager.class);
  Network net=cm.getActiveNetwork(); NetworkCapabilities nc=cm.getNetworkCapabilities(net);
  if(nc==null||!nc.hasTransport(NetworkCapabilities.TRANSPORT_WIFI))throw new IOException("Connect to shop Wi-Fi.");
  SSLContext ssl=SSLContext.getInstance("TLS");
  ssl.init(null,new TrustManager[]{new X509TrustManager(){
   public X509Certificate[] getAcceptedIssuers(){return new X509Certificate[0];}
   public void checkClientTrusted(X509Certificate[] c,String a)throws java.security.cert.CertificateException{throw new java.security.cert.CertificateException();}
   public void checkServerTrusted(X509Certificate[] c,String a)throws java.security.cert.CertificateException{
    try{if(c.length>0&&hex(c[0].getEncoded()).startsWith(pin)){c[0].checkValidity();return;}}catch(Exception e){}
    throw new java.security.cert.CertificateException("PC fingerprint mismatch");
   }
  }},null);
  HttpsURLConnection h=(HttpsURLConnection)net.openConnection(new URL("https://"+host+":8742/"+op));
  h.setConnectTimeout(4500);h.setReadTimeout(8000);h.setInstanceFollowRedirects(false);h.setSSLSocketFactory(ssl.getSocketFactory());
  h.setHostnameVerifier((name,session)->host.equals(name));
  if(!op.equals("connect"))h.setRequestProperty("X-Shop",p.getString("token",""));
  h.setRequestProperty("Content-Type","application/json");h.setDoOutput(true);
  try{byte[] data=body.toString().getBytes("UTF-8");h.setFixedLengthStreamingMode(data.length);
   try(OutputStream out=h.getOutputStream()){out.write(data);}
   try(Scanner sc=new Scanner(h.getResponseCode()==200?h.getInputStream():h.getErrorStream(),"UTF-8")){
    JSONObject j=new JSONObject(sc.useDelimiter("\\A").next());if(j.has("error"))throw new IOException(j.getString("error"));return j;
   }
  }finally{h.disconnect();}
 }
 static synchronized void flush(Context c)throws Exception{
  SharedPreferences p=pref(c);
  if(!p.getBoolean("enabled",false)||!p.contains("token"))return;
  for(String k:p.getAll().keySet())if(k.startsWith("pending-")){
   JSONObject obj=new JSONObject(p.getString(k,"{}"));
   if(System.currentTimeMillis()-obj.getLong("time")<604800000L)post(c,"alert",obj);
   p.edit().remove(k).apply();
  }
 }
 @Override public void onNotificationPosted(StatusBarNotification sb){
  String pkg=sb.getPackageName();
  String provider=pkg.equals("com.paytm.business")?"Paytm":pkg.equals("com.google.android.apps.nbu.paisa.merchant")?"Google Pay":"";
  if(provider.isEmpty()||!pref(this).getBoolean("enabled",false)||!pref(this).contains("token"))return;
  Notification n=sb.getNotification();if((n.flags&Notification.FLAG_GROUP_SUMMARY)!=0)return;
  String text=(n.extras.getCharSequence(Notification.EXTRA_TITLE,"")+" "+n.extras.getCharSequence(Notification.EXTRA_TEXT,"")).toLowerCase(Locale.ROOT);
  if(text.matches("(?s).*(otp|failed|refund|pending|request|revers|settlement|daily|total|cashback|verification|debited).*")||!text.matches("(?s).*(received|credited|प्राप्त|मिले).*"))return;
  Matcher m=Pattern.compile("(?:₹|rs\\.?|inr)\\s*([0-9][0-9,]*(?:\\.[0-9]{1,2})?)").matcher(text);
  if(!m.find())return;String amount=m.group(1).replace(",","");if(m.find())return;
  try{
   String id=hex((sb.getKey()+":"+sb.getPostTime()+":"+amount).getBytes("UTF-8"));
   JSONObject j=new JSONObject().put("id",id).put("time",sb.getPostTime()).put("amount",amount).put("provider",provider);
   pref(this).edit().putString("pending-"+id,j.toString()).apply();
   new Thread(()->{try{flush(this);}catch(Exception ignored){}}).start();
  }catch(Exception ignored){}
 }
}