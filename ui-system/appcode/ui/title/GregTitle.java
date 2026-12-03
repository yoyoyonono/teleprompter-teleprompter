package appcode.ui.title;

import com.rsc_games.velocity.audio.MusicClip;
import com.rsc_games.velocity.sprite.ui.AnchorPoint;
import com.rsc_games.velocity.sprite.ui.UIImage;
import com.rsc_games.velocity.util.Transform;
import com.rsc_games.velocity.util.Vector2;

public class GregTitle extends UIImage {
    MusicClip song;
    int ticks = 0;

    public GregTitle(AnchorPoint anchor, Transform transform, String name, String imagename, boolean playMusic) {
        super(anchor, transform, name, imagename);

        if (playMusic)
            song = new MusicClip("./resources/title/tele-menu-new-reduced.wav", true, 8f, 0.6f);

        this.transform.setZOrder(-1000);
    }

    @Override 
    protected void onInit() {
        if (song != null)
            song.play();
    }

    float cyclicA(float t) {
        return (float)Math.sin(0.05f * t);
    }

    float cyclicB(float t) {
        return (float)Math.cos(0.03f * t);
    }

    @Override 
    protected void onTick() {
        ticks++;

        if (song != null)
            song.tickRefillBuffers();

        this.transform.setScale(new Vector2(cyclicA(ticks), cyclicB(ticks)));
    }
}