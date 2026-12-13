INSTALL_APK - วิธีติดตั้งแอปบนโทรศัพท์ Android
==============================================

ไฟล์ติดตั้งที่แนะนำ:
  Build_Windows\Biomechanics-App-debug.apk

ไฟล์นี้สร้างจากซอร์สปัจจุบันด้วย Build_Windows\build_windows.bat
ส่วน Build_Windows\Biomechanics-App.apk เป็นไฟล์เดิมที่เก็บไว้ และอาจไม่ใช่
รุ่นล่าสุด

วิธีที่ 1: คัดลอกไฟล์ APK ไปติดตั้ง
----------------------------------
1. สร้าง APK ใหม่โดยรัน Build_Windows\build_windows.bat บน Windows
   (ต้องติดตั้ง Android Studio/Android SDK และใช้ JDK 17 ขึ้นไป)
2. คัดลอก Build_Windows\Biomechanics-App-debug.apk ไปยังโทรศัพท์
   ผ่านสาย USB, Google Drive หรือวิธีถ่ายโอนไฟล์ที่เชื่อถือได้
3. เปิดไฟล์ APK จากแอป Files/ตัวจัดการไฟล์
4. หาก Android ถาม ให้เปิดสิทธิ์ “ติดตั้งแอปที่ไม่รู้จัก” สำหรับแอปที่ใช้เปิด
   ไฟล์ APK; ชื่อเมนูอาจแตกต่างกันตามยี่ห้อและเวอร์ชัน Android
5. ยืนยัน Install แล้วเปิดแอป Biomechanics

วิธีที่ 2: ติดตั้งผ่าน ADB
-------------------------
1. เปิด Developer options และ USB debugging บนโทรศัพท์
2. ต่อโทรศัพท์เข้ากับเครื่อง Windows และยอมรับข้อความอนุญาต USB debugging
3. เปิด Terminal/PowerShell ที่โฟลเดอร์รากโครงการ แล้วรัน:

   adb install -r "Build_Windows\Biomechanics-App-debug.apk"

คำสั่ง adb ต้องอยู่ใน PATH หรือเรียก adb.exe จากโฟลเดอร์ Android SDK
platform-tools

ข้อควรทราบ
----------
- ไฟล์นี้เป็น debug APK สำหรับติดตั้งทดสอบ ไม่ใช่แพ็กเกจ release สำหรับ
  เผยแพร่บน Play Store
- หากติดตั้งทับแอปเดิมแล้ว Android แจ้งว่า signature ไม่ตรง ต้องตรวจสอบว่า
  APK เดิมมาจาก signing key เดียวกันหรือไม่ การถอนแอปเดิมอาจลบข้อมูลในเครื่อง
  เช่นประวัติการวิเคราะห์ ควรสำรองข้อมูลก่อนถอนการติดตั้ง
- แอปต้องเชื่อมต่อ FastAPI Backend หากต้องการวิเคราะห์วิดีโอผ่านเซิร์ฟเวอร์
  ตรวจ URL ของ Backend ในหน้าตั้งค่า Server ของแอปก่อนเริ่มวิเคราะห์
